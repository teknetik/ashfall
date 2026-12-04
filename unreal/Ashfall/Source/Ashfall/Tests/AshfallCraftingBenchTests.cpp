// Ports (Ashfall.Crafting.*) of the logic parts of Unity Tests/Editor/CraftingSkillsToolsTests.cs, CraftingProgressionPolishTests.cs,
// SteadyHandsCraftTests.cs, SteadyHandsTwoVisitTests.cs, BenchStationTests.cs, BrannJobsTests.cs, WardenKitTests.cs,
// ArmourEconomyTests.cs and BermsProgressionDataTests.cs. What is not ported (scene, prefab, UI, FieldOrderProgress,
// DialogueFlow, AssemblyJob/AssemblySession, PlayerCombat) is listed in the file header comment of each section below.
#include "Tests/AshfallCraftingTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCraftingText.h"
#include "Game/AshfallIngredientAllocator.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallQuestConditions.h"
#include "Game/AshfallWeaponLoadout.h"
#if __has_include("Game/AshfallStashModel.h")
#include "Game/AshfallStashModel.h"
#define ASHFALL_CRAFTING_TESTS_HAVE_STASH 1
#else
#define ASHFALL_CRAFTING_TESTS_HAVE_STASH 0
#endif

using namespace AshfallCraftingTests;

namespace AshfallCraftingBenchTests
{
	static const TCHAR* GiftTopic = TEXT("npc_brann:toolkit");
	static const TCHAR* GripItem = TEXT("grip_stabilised_pistol");
	static const TCHAR* Pistol = TEXT("weapon_scrap_pistol");
	static const TCHAR* Broken = TEXT("scavenger_pistol_broken");

	static FAshfallNpcDefinition Npc(const TCHAR* Name)
	{
		FAshfallNpcDefinition Definition;
		FString Error;
		const bool bOk = FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(*(FString(Name) + TEXT(".json"))), Definition, Error);
		checkf(bOk, TEXT("%s: %s"), Name, *Error);
		return Definition;
	}

	/** C# Run of CraftingSkillsToolsTests: the real character catalog, the timer route, optionally no toolkit. */
	struct FSkills
	{
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		TUniquePtr<FAshfallCraftingModel> Model;
		explicit FSkills(TSharedRef<FAshfallCraftingCatalog> Catalog = Data(), bool bToolkit = true)
		{
			Pack = NewPack(City().Items);
			if (!bToolkit && Pack->Quantity(FName(TEXT("field_toolkit"))) > 0)
			{
				FString R;
				Pack->TryApply({ { FName(TEXT("field_toolkit")), -Pack->Quantity(FName(TEXT("field_toolkit"))) } }, 0, R);
			}
			Character = MakeUnique<FAshfallCharacterModel>(Chars(), *Pack);
			Model = MakeUnique<FAshfallCraftingModel>(Catalog, City().Items, *Pack, [] { return true; }, FString(), Character.Get());
			Model->HandsOnAvailable = [](const FString&) { return false; };
		}
	};

	/** C# Run of SteadyHandsCraftTests: engineering 20, the bench route (no HandsOnAvailable), the grip known. */
	struct FBench
	{
		FAshfallCharacterCatalog CharacterCatalog;
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		TUniquePtr<FAshfallCraftingModel> Model;
		bool bPistol = true;
		FBench()
		{
			FAshfallCharacterSkill& Skill = CharacterCatalog.Skills.AddDefaulted_GetRef();
			Skill.Id = TEXT("engineering");
			Skill.Initial = 20;
			Pack = NewPack(City().Items);
			Character = MakeUnique<FAshfallCharacterModel>(CharacterCatalog, *Pack);
			Model = MakeUnique<FAshfallCraftingModel>(Data(), City().Items, *Pack, [this] { return bPistol; }, FString(), Character.Get());
			Model->Unlock(GripRecipe);
		}
		FAshfallShopModel& P() const { return *Pack; }
		FAshfallCraftingModel& M() const { return *Model; }
	};

	static FAshfallAssemblyResult Result(EAshfallCraftQuality Q, const TArray<FAshfallItemStack>& By = {})
	{
		FAshfallAssemblyResult R;
		R.RecipeId = GripRecipe;
		R.Quality = Q;
		R.Score = Q == EAshfallCraftQuality::Fine ? .9f : Q == EAshfallCraftQuality::Standard ? .7f : .4f;
		R.Faults = 1;
		R.Seconds = 900;
		R.Byproducts = By;
		return R;
	}

	static TMap<FName, int32> Inputs(const FAshfallAssemblyTicket& T)
	{
		TMap<FName, int32> Result;
		for (const FAshfallItemStack& S : T.Inputs) Result.Add(S.ItemId, S.Quantity);
		return Result;
	}

	static void GiveLateParts(FAutomationTestBase& Test, FAshfallShopModel& Pack)
	{
		Give(Test, Pack, { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
	}

	static FAshfallCraftingState RoundTrip(FAutomationTestBase& Test, const FAshfallCraftingState& State, FString* OutJson = nullptr)
	{
		const FString Json = State.ToJsonString();
		if (OutJson) *OutJson = Json;
		FAshfallCraftingState Back;
		FString Error;
		Test.TestTrue(*Error, FAshfallCraftingState::FromJsonString(Json, Back, Error));
		return Back;
	}

	static FAshfallCraftingState ParseState(FAutomationTestBase& Test, const TCHAR* Json)
	{
		FAshfallCraftingState State;
		FString Error;
		Test.TestTrue(*Error, FAshfallCraftingState::FromJsonString(Json, State, Error));
		return State;
	}
}

using namespace AshfallCraftingBenchTests;

// ==== CraftingSkillsToolsTests. Not ported: BrannOffersTheToolkitTalkOnlyBeforeHeHasGivenIt (DialogueFlow),
// SteadyHandsStillWorksEndToEndWithTheToolkitFromBrann (FieldOrderProgress); the dialogue-condition half of DataShape... ====

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSkillsDataShape, "Ashfall.Crafting.DataShapeSkillsToolsAndBrannsGift", AshfallTests::Flags)
bool FAshfallCraftingSkillsDataShape::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	const FAshfallCraftRecipe& Grip = *D.FindRecipe(GripRecipe);
	TestEqual(TEXT("grip tools"), Grip.RequiredTools, TArray<FString>({ TEXT("tool:screwdriver") }));
	TestEqualSensitive(TEXT("grip skill"), Grip.Skill, FString(TEXT("engineering")));
	TestTrue(TEXT("xp"), Grip.CraftXp > 0);
	TestTrue(TEXT("use"), Grip.SkillUse > 0);
	TestTrue(TEXT("toolkit tag"), City().FindItem(N(TEXT("field_toolkit")))->HasTag(TEXT("tool:screwdriver")));
	TestEqual(TEXT("rifle item-id tool"), D.FindRecipe(TEXT("recipe_field_rifle"))->RequiredTools, TArray<FString>({ TEXT("field_toolkit") }));
	const TArray<FString>& Tools = D.Stations.FindByPredicate([](const FAshfallCraftStation& S) { return S.Id == Station; })->Tools;
	for (const TCHAR* T : { TEXT("tool:vise"), TEXT("tool:grinder"), TEXT("tool:solder"), TEXT("tool:nanite_press"), TEXT("tool:welder") }) TestTrue(T, Tools.Contains(T));
	for (const FAshfallCraftRecipe& R : D.Recipes)
	{
		if (R.CraftXp > 0 || R.SkillUse > 0)
		{
			TestTrue(*(R.Id + TEXT(" names a real skill")), Chars().Skills.ContainsByPredicate([&R](const FAshfallCharacterSkill& S) { return S.Id == R.Skill; }));
		}
		TestTrue(*R.Id, R.SkillUse <= D.UseGainCap);
	}
	TestTrue(TEXT("one gift"), D.NodeGifts.Num() == 1 && D.NodeGifts[0].Topic == GiftTopic);
	const FAshfallNpcDefinition Brann = Npc(TEXT("npc_brann"));
	const FAshfallDialogueNode* Node = Brann.FindNode(TEXT("toolkit"));
	TestTrue(TEXT("toolkit node voiced"), Node && !Node->Voice.IsEmpty());
	for (const FAshfallDialogueEntry& E : Brann.Entries)
	{
		if (E.Node == TEXT("toolkit")) TestEqual(TEXT("entry condition"), FAshfallQuestConditions::Problems(E.Requires).Num(), 0);
	}
	if (Node)
	{
		for (const FAshfallDialogueChoice& C : Node->Choices)
		{
			TestEqual(*C.Id, FAshfallQuestConditions::Problems(C.Requires).Num(), 0);
			TestTrue(*C.Id, C.Next.IsEmpty() || Brann.FindNode(C.Next) != nullptr);
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingNoGripWithoutTheToolkit, "Ashfall.Crafting.NoGripWithoutTheToolkitAndTheBenchSaysWhy", AshfallTests::Flags)
bool FAshfallCraftingNoGripWithoutTheToolkit::RunTest(const FString& Parameters)
{
	FSkills Run(Data(), false);
	Run.Model->OrderStarted(TEXT("order_steady_hands"));
	GiveGripParts(*this, *Run.Pack);
	FString Reason;
	TestFalse(TEXT("cannot"), Run.Model->CanCraft(GripRecipe, Station, Reason));
	TestEqualSensitive(TEXT("missing_tool"), Reason, FString(TEXT("missing_tool")));
	TestFalse(TEXT("try"), Run.Model->TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("nothing used"), Run.Pack->Quantity(N(TEXT("droid_servo_damaged"))), 1);
	const FString Text = FAshfallCraftingText::Reason(Reason, Run.Model.Get(), Run.Model->Recipe(GripRecipe));
	TestTrue(*Text, Text.Contains(TEXT("Screwdriver")) && Text.Contains(TEXT("Field Toolkit")));
	TestEqualSensitive(TEXT("missing state"), Run.Model->ToolState(TEXT("tool:screwdriver"), Station), FString(TEXT("missing")));
	TestTrue(TEXT("tool line"), FAshfallCraftingText::ToolLine(Run.Model.Get(), TEXT("tool:screwdriver"), Station).Contains(TEXT("missing")));
	Give(*this, *Run.Pack, { { N(TEXT("field_toolkit")), 1 } });
	TestTrue(*Reason, Run.Model->CanCraft(GripRecipe, Station, Reason));
	TestEqualSensitive(TEXT("carried"), Run.Model->ToolState(TEXT("tool:screwdriver"), Station), FString(TEXT("carried")));
	TestTrue(*Reason, Run.Model->TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("tool kept"), Run.Pack->Quantity(N(TEXT("field_toolkit"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingStationToolsSatisfyTags, "Ashfall.Crafting.StationToolsSatisfyTagsAndCarriedItemsMatchByTagOrId", AshfallTests::Flags)
bool FAshfallCraftingStationToolsSatisfyTags::RunTest(const FString& Parameters)
{
	TSharedRef<FAshfallCraftingCatalog> D = Data();
	FAshfallCraftRecipe& Grip = *D->FindRecipe(GripRecipe);
	Grip.RequiredTools = { TEXT("tool:vise") };
	D->Stations.Add({ TEXT("station_plain"), TEXT("Plain bench"), {} });
	Grip.StationId.Reset();
	FSkills Run(D, false);
	Run.Model->OrderStarted(TEXT("order_steady_hands"));
	GiveGripParts(*this, *Run.Pack);
	FString Reason;
	TestTrue(*Reason, Run.Model->CanCraft(GripRecipe, Station, Reason));
	TestEqualSensitive(TEXT("bench"), Run.Model->ToolState(TEXT("tool:vise"), Station), FString(TEXT("bench")));
	TestTrue(TEXT("line"), FAshfallCraftingText::ToolLine(Run.Model.Get(), TEXT("tool:vise"), Station).Contains(TEXT("at this bench")));
	TestFalse(TEXT("plain bench"), Run.Model->CanCraft(GripRecipe, TEXT("station_plain"), Reason));
	TestEqualSensitive(TEXT("missing_tool"), Reason, FString(TEXT("missing_tool")));
	TestTrue(TEXT("names the vise"), FAshfallCraftingText::Reason(Reason, Run.Model.Get(), &Grip).Contains(TEXT("Bench vise")));
	TestTrue(*Reason, Run.Model->TryCraft(GripRecipe, Station, Reason));
	Grip.RequiredTools = { TEXT("tool:screwdriver") };
	TestFalse(TEXT("bench has no screwdriver"), Run.Model->CanCraft(GripRecipe, Station, Reason));
	Give(*this, *Run.Pack, { { N(TEXT("field_toolkit")), 1 }, { N(Broken), 1 }, { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
	TestTrue(*Reason, Run.Model->CanCraft(GripRecipe, Station, Reason));
	Grip.RequiredTools = { TEXT("field_toolkit") };
	TestTrue(*Reason, Run.Model->CanCraft(GripRecipe, Station, Reason));
	Give(*this, *Run.Pack, { { N(TEXT("field_toolkit")), -1 } });
	TestFalse(TEXT("item id tool gone"), Run.Model->CanCraft(GripRecipe, Station, Reason));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingGrantsXpAndSkillUse, "Ashfall.Crafting.CraftingGrantsXpAndAnEarnedSkillUseGainThatIsCappedAndDiminishing", AshfallTests::Flags)
bool FAshfallCraftingGrantsXpAndSkillUse::RunTest(const FString& Parameters)
{
	FSkills Run;
	const FAshfallCraftRecipe& Recipe = *Run.Model->Recipe(GripRecipe);
	Run.Model->OrderStarted(TEXT("order_steady_hands"));
	const int32 Skill0 = Run.Character->TrainedSkill(TEXT("engineering"));
	GiveGripParts(*this, *Run.Pack);
	FString Reason;
	TestTrue(*Reason, Run.Model->TryCraft(GripRecipe, Station, Reason));
	const FAshfallCraftAward* Award = Run.Model->LastAward();
	TestTrue(TEXT("award"), Award != nullptr);
	if (!Award) return false;
	TestEqual(TEXT("xp"), Award->Xp, Recipe.CraftXp);
	TestEqual(TEXT("experience"), Run.Character->Experience(), Recipe.CraftXp);
	TestEqual(TEXT("full first gain"), Award->SkillGain, Recipe.SkillUse, 1e-4f);
	TestEqual(TEXT("whole points"), Run.Character->TrainedSkill(TEXT("engineering")), Skill0 + int32(Recipe.SkillUse));
	const FString Text = FAshfallCraftingText::AwardText(Run.Model.Get(), Award);
	TestTrue(*Text, Text.Contains(TEXT("XP")) && Text.Contains(TEXT("Engineering")));
	TArray<float> Gains = { Award->SkillGain };
	for (int32 Index = 0; Index < 8; ++Index)
	{
		Give(*this, *Run.Pack, { { N(GripItem), -Run.Pack->Quantity(N(GripItem)) } });
		GiveGripParts(*this, *Run.Pack);
		TestTrue(*Reason, Run.Model->TryCraft(GripRecipe, Station, Reason));
		Gains.Add(Run.Model->LastAward() ? Run.Model->LastAward()->SkillGain : 0.f);
	}
	TestEqual(TEXT("halves"), Gains[1], Gains[0] * Shipped().UseRepeatFactor, 1e-4f);
	TestEqual(TEXT("halves again"), Gains[2], Gains[1] * Shipped().UseRepeatFactor, 1e-4f);
	for (int32 Index = 1; Index < Gains.Num(); ++Index) TestTrue(TEXT("never grows"), Gains[Index] <= Gains[Index - 1]);
	TestEqual(TEXT("stops"), Gains.Last(), 0.f);
	float Total = 0.f;
	for (const float G : Gains) Total += G;
	TestTrue(TEXT("bounded"), Total <= Recipe.SkillUse * 2 + 1e-3f);
	TestEqual(TEXT("accumulates"), float(Run.Character->TrainedSkill(TEXT("engineering")) - Skill0) + Run.Character->SkillUseProgress(TEXT("engineering")), Total, .01f);
	const FAshfallCharacterSkill* Engineering = Chars().Skills.FindByPredicate([](const FAshfallCharacterSkill& S) { return S.Id == TEXT("engineering"); });
	TestTrue(TEXT("levelling is the main route"), Engineering && Engineering->TrainingStep > Recipe.SkillUse * 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingUseGainIsCapped, "Ashfall.Crafting.UseGainIsCappedPerCraftAndAGainOnlyHappensOnACompletedCraft", AshfallTests::Flags)
bool FAshfallCraftingUseGainIsCapped::RunTest(const FString& Parameters)
{
	TSharedRef<FAshfallCraftingCatalog> D = Data();
	FAshfallCraftRecipe& Recipe = *D->FindRecipe(GripRecipe);
	Recipe.SkillUse = 50;
	D->UseGainCap = 1.5f;
	FSkills Run(D);
	Run.Model->OrderStarted(TEXT("order_steady_hands"));
	TestEqual(TEXT("cap"), Run.Model->UseGain(&Recipe, 0), 1.5f);
	const float P0 = Run.Character->SkillUseProgress(TEXT("engineering"));
	const int32 S0 = Run.Character->TrainedSkill(TEXT("engineering"));
	FString Reason;
	TestFalse(TEXT("failed craft"), Run.Model->TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("no xp"), Run.Character->Experience(), 0);
	TestEqual(TEXT("no skill"), Run.Character->TrainedSkill(TEXT("engineering")), S0);
	GiveGripParts(*this, *Run.Pack);
	TestTrue(*Reason, Run.Model->TryCraft(GripRecipe, Station, Reason));
	TestEqual(TEXT("1.5 gained"), float(Run.Character->TrainedSkill(TEXT("engineering")) - S0) + Run.Character->SkillUseProgress(TEXT("engineering")) - P0, 1.5f, .002f);
	Recipe.Skill.Reset();
	TestEqual(TEXT("no skill, no use"), Run.Model->UseGain(&Recipe, 0), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSkillUseSaves, "Ashfall.Crafting.SkillUseSavesAndOlderCharacterSavesStillLoad", AshfallTests::Flags)
bool FAshfallCraftingSkillUseSaves::RunTest(const FString& Parameters)
{
	FSkills Run;
	FAshfallCharacterModel& Character = *Run.Character;
	int32 Whole = 0;
	TestTrue(TEXT("grant"), Character.GrantSkillUse(TEXT("engineering"), 1.75f, Whole));
	TestEqual(TEXT("one whole"), Whole, 1);
	TestEqual(TEXT(".75"), Character.SkillUseProgress(TEXT("engineering")), .75f, .001f);
	TestFalse(TEXT("unknown"), Character.GrantSkillUse(TEXT("nope"), 1, Whole));
	TestFalse(TEXT("zero"), Character.GrantSkillUse(TEXT("engineering"), 0, Whole));
	const TSharedRef<FJsonObject> Json = Character.Capture().ToJson();
	TUniquePtr<FAshfallShopModel> Pack2 = NewPack(City().Items);
	FAshfallCharacterModel Restored(Chars(), *Pack2);
	const FAshfallCharacterState State = FAshfallCharacterState::FromJson(Json);
	Restored.Restore(&State);
	TestEqual(TEXT("trained"), Restored.TrainedSkill(TEXT("engineering")), Character.TrainedSkill(TEXT("engineering")));
	TestEqual(TEXT("progress"), Restored.SkillUseProgress(TEXT("engineering")), .75f, .001f);
	Restored.GrantSkillUse(TEXT("engineering"), .5f, Whole);
	TestEqual(TEXT("crosses"), Whole, 1);
	TestEqual(TEXT(".25"), Restored.SkillUseProgress(TEXT("engineering")), .25f, .001f);
	FAshfallCharacterState Old = FAshfallCharacterState::FromJson(Json);
	Old.UseProgress.Reset();
	const TSharedRef<FJsonObject> OlderJson = Character.Capture().ToJson();
	OlderJson->RemoveField(TEXT("useProgress"));
	const FAshfallCharacterState Older = FAshfallCharacterState::FromJson(OlderJson);
	for (const FAshfallCharacterState* S : { static_cast<const FAshfallCharacterState*>(&Old), &Older })
	{
		TUniquePtr<FAshfallShopModel> Pack3 = NewPack(City().Items);
		FAshfallCharacterModel Fresh(Chars(), *Pack3);
		TestEqual(TEXT("clean"), Fresh.Restore(S).Num(), 0);
		TestEqual(TEXT("no progress"), Fresh.SkillUseProgress(TEXT("engineering")), 0.f);
		TestEqual(TEXT("trained kept"), Fresh.TrainedSkill(TEXT("engineering")), Character.TrainedSkill(TEXT("engineering")));
	}
	const FAshfallCharacterSkill* Engineering = Chars().Skills.FindByPredicate([](const FAshfallCharacterSkill& S) { return S.Id == TEXT("engineering"); });
	TestTrue(TEXT("grant huge"), Character.GrantSkillUse(TEXT("engineering"), 100000, Whole));
	TestTrue(TEXT("capped"), Engineering && Character.TrainedSkill(TEXT("engineering")) <= Engineering->Maximum);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingBrannGivesTheToolkitOnce, "Ashfall.Crafting.BrannGivesTheToolkitOnceOnlyWhenTheHandsAreEmpty", AshfallTests::Flags)
bool FAshfallCraftingBrannGivesTheToolkitOnce::RunTest(const FString& Parameters)
{
	FSkills Run(Data(), false);
	TSet<FString> Flags;
	auto HasFlag = [&Flags](const FString& F) { return Flags.Contains(F); };
	FString Flag;
	TestTrue(TEXT("another node gives nothing"), Run.Model->Gift(TEXT("npc_brann:greeting"), HasFlag, Flag) == nullptr);
	TestTrue(TEXT("no flag"), Flag.IsEmpty());
	const FAshfallItemSpec* Given = Run.Model->Gift(GiftTopic, HasFlag, Flag);
	TestTrue(TEXT("toolkit"), Given && Given->Id == N(TEXT("field_toolkit")));
	TestEqual(TEXT("carried"), Run.Pack->Quantity(N(TEXT("field_toolkit"))), 1);
	TestEqualSensitive(TEXT("flag"), Flag, FString(TEXT("brann_toolkit")));
	Flags.Add(Flag);
	Give(*this, *Run.Pack, { { N(TEXT("field_toolkit")), -1 } });
	TestTrue(TEXT("once only"), Run.Model->Gift(GiftTopic, HasFlag, Flag) == nullptr);
	TestEqual(TEXT("none"), Run.Pack->Quantity(N(TEXT("field_toolkit"))), 0);
	FSkills Run2;
	TestEqual(TEXT("new games carry one"), Run2.Pack->Quantity(N(TEXT("field_toolkit"))), 1);
	TSet<FString> NoFlags;
	TestTrue(TEXT("nothing given"), Run2.Model->Gift(GiftTopic, [&NoFlags](const FString& F) { return NoFlags.Contains(F); }, Flag) == nullptr);
	TestTrue(TEXT("no flag spent"), Flag.IsEmpty());
	TestEqual(TEXT("still one"), Run2.Pack->Quantity(N(TEXT("field_toolkit"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingEveryExistingRecipeStaysCraftable, "Ashfall.Crafting.EveryExistingRecipeStaysCraftableByItsQuestPath", AshfallTests::Flags)
bool FAshfallCraftingEveryExistingRecipeStaysCraftable::RunTest(const FString& Parameters)
{
	const FAshfallCityCatalog& C = City();
	for (const FAshfallCraftRecipe& Template : Shipped().Recipes)
	{
		TSharedRef<FAshfallCraftingCatalog> D = Data();
		FAshfallCraftRecipe& Recipe = *D->FindRecipe(Template.Id);
		Recipe.Requirements.Reset(); // skill levels are the quest path's job; this test is about parts and tools
		FSkills Run(D);
		if (Run.Pack->Quantity(N(TEXT("field_toolkit"))) == 0)
		{
			FString Flag;
			TestTrue(TEXT("gift"), Run.Model->Gift(GiftTopic, [](const FString&) { return false; }, Flag) != nullptr);
		}
		for (const FString& Id : Recipe.RequiredSchematics) Run.Model->Unlock(Id);
		Run.Model->Unlock(Recipe.Id);
		if (!Recipe.RequiresWeaponId.IsEmpty())
		{
			const FAshfallCraftWeapon* W = D->FindWeapon(Recipe.RequiresWeaponId);
			if (W && Run.Pack->Quantity(W->ItemId) == 0) Give(*this, *Run.Pack, { { W->ItemId, 1 } });
		}
		for (const FAshfallCraftIngredient& Input : Recipe.Inputs)
		{
			const FAshfallItemSpec* Item = Input.IsItem() ? C.FindItem(Input.ItemName()) : C.Items.FindByPredicate([&Input](const FAshfallItemSpec& I) { return I.HasTag(Input.Id); });
			if (!TestNotNull(*(Recipe.Id + TEXT("/") + Input.Id), Item)) continue;
			const int32 Count = Item->MaxStack > 0 ? FMath::Min(Input.Quantity, Item->MaxStack) : Input.Quantity;
			Give(*this, *Run.Pack, { { Item->Id, Count } });
		}
		FString Reason;
		const bool bOk = Run.Model->CanCraft(Recipe.Id, Recipe.StationId, Reason);
		TestTrue(*(Recipe.Id + TEXT(": ") + Reason + TEXT(" ") + FAshfallCraftingText::Reason(Reason, Run.Model.Get(), &Recipe)), bOk);
	}
	return true;
}

// ==== CraftingProgressionPolishTests. Not ported: FieldOrderProgressDetectsFittedModOnNonDefaultWeapon (FieldOrderProgress). ====

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRejectOverCapacityBeforeTimer, "Ashfall.Crafting.CanCraftAndBeginCraftRejectOverCapacityBeforeStartingTimer", AshfallTests::Flags)
bool FAshfallCraftingRejectOverCapacityBeforeTimer::RunTest(const FString& Parameters)
{
	TArray<FAshfallItemSpec> Items = { AshfallTests::Item(TEXT("part"), TEXT("Part"), 0, 0), AshfallTests::Item(TEXT("heavy"), TEXT("Heavy Module"), 0, 0) };
	Items[0].WeightKg = 1;
	Items[1].WeightKg = 50;
	TUniquePtr<FAshfallShopModel> Pack = NewPack(Items);
	Give(*this, *Pack, { { N(TEXT("part")), 1 } });
	FAshfallCharacterCatalog Catalog;
	for (const TCHAR* Id : { TEXT("carryCapacity"), TEXT("storageCapacity") })
	{
		FAshfallCharacterDerivedStat& Stat = Catalog.DerivedStats.AddDefaulted_GetRef();
		Stat.Id = Id;
		Stat.Initial = 10;
	}
	FAshfallCharacterModel Character(Catalog, *Pack);
	Character.HookPackCapacity();
	TSharedRef<FAshfallCraftingCatalog> D = MakeShared<FAshfallCraftingCatalog>();
	FAshfallCraftWeapon& W = D->Weapons.AddDefaulted_GetRef();
	W.Id = TEXT("weapon_scrap_pistol");
	W.Name = TEXT("Scrap Pistol");
	FAshfallCraftRecipe& R = D->Recipes.AddDefaulted_GetRef();
	R.Id = TEXT("r_heavy");
	R.Name = TEXT("Heavy Module");
	R.bKnownByDefault = true;
	R.OutputItemId = N(TEXT("heavy"));
	R.CraftSeconds = 5;
	R.Inputs = { { TEXT("item"), TEXT("part"), 1 } };
	FAshfallCraftingModel Model(D, Items, *Pack, [] { return true; }, FString(), &Character);
	Model.HandsOnAvailable = [](const FString&) { return false; };
	FString Reason;
	TestFalse(TEXT("cannot craft"), Model.CanCraft(TEXT("r_heavy"), FString(), Reason));
	TestTrue(*Reason, Reason.Contains(TEXT("capacity")));
	TestFalse(TEXT("cannot begin"), Model.BeginCraft(TEXT("r_heavy"), FString(), 0, Reason));
	TestTrue(TEXT("no job"), Model.Job() == nullptr);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingActiveRepairBlocksCraft, "Ashfall.Crafting.ActiveRepairJobBlocksCraftAndOverhaulAndRestoreClearsLastAward", AshfallTests::Flags)
bool FAshfallCraftingActiveRepairBlocksCraft::RunTest(const FString& Parameters)
{
	FSkills Run;
	FString Reason;
	TestTrue(TEXT("unlock"), Run.Model->Unlock(TEXT("recipe_wound_coil")));
	Give(*this, *Run.Pack, { { N(TEXT("copper_filament")), 3 } });
	TestTrue(*Reason, Run.Model->TryCraft(TEXT("recipe_wound_coil"), Station, Reason));
	TestTrue(TEXT("award"), Run.Model->LastAward() != nullptr);
	Run.Model->Restore(nullptr);
	TestTrue(TEXT("restore clears the award"), Run.Model->LastAward() == nullptr);
	Run.Model->Loadout().Wear(40);
	TestTrue(*Reason, Run.Model->BeginRepair(Run.Model->Loadout().WeaponId(), 1.f, Reason));
	TestTrue(TEXT("repair job"), Run.Model->RepairJob() != nullptr);
	TestFalse(TEXT("craft busy"), Run.Model->BeginCraft(TEXT("recipe_wound_coil"), Station, 1.f, Reason));
	TestEqualSensitive(TEXT("busy"), Reason, FString(TEXT("busy")));
	TestFalse(TEXT("overhaul busy"), Run.Model->CanOverhaul(Run.Model->Loadout().WeaponId(), Station, Reason));
	TestEqualSensitive(TEXT("busy 2"), Reason, FString(TEXT("busy")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTextNamesMissingPrerequisites, "Ashfall.Crafting.CraftingTextNamesMissingPrerequisiteWeaponAndModTools", AshfallTests::Flags)
bool FAshfallCraftingTextNamesMissingPrerequisites::RunTest(const FString& Parameters)
{
	FRun Run;
	Run.bPistol = false;
	const FAshfallCraftRecipe* RifleMod = Shipped().Recipes.FindByPredicate([](const FAshfallCraftRecipe& R) { return R.RequiresWeaponId == TEXT("weapon_field_rifle"); });
	TestTrue(TEXT("rifle"), FAshfallCraftingText::Reason(TEXT("missing_weapon"), &Run.M(), RifleMod).Contains(TEXT("Field Rifle")));
	FAshfallCraftRecipe Synthetic;
	Synthetic.Id = TEXT("r_dep");
	Synthetic.RequiredSchematics = { GripRecipe };
	TestTrue(TEXT("schematic"), FAshfallCraftingText::Reason(TEXT("missing_schematic"), &Run.M(), &Synthetic).Contains(TEXT("Stabilised Pistol Grip")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAllocatorGuardsNulls, "Ashfall.Crafting.IngredientAllocatorGuardsNullsAndShortCircuitsImpossibleNeeds", AshfallTests::Flags)
bool FAshfallCraftingAllocatorGuardsNulls::RunTest(const FString& Parameters)
{
	FAshfallIngredientAllocator::FConsumption Out;
	const TArray<FAshfallItemSpec> NoItems;
	TestFalse(TEXT("null inputs"), FAshfallIngredientAllocator::TryAllocate(nullptr, &NoItems, [](FName) { return 0; }, Out));
	const TArray<FAshfallCraftIngredient> One = { { TEXT("item"), TEXT("x"), 1 } };
	TestFalse(TEXT("null catalog"), FAshfallIngredientAllocator::TryAllocate(&One, nullptr, [](FName) { return 1; }, Out));
	TArray<FAshfallItemSpec> Items;
	for (const TCHAR* Id : { TEXT("a"), TEXT("b"), TEXT("c") })
	{
		FAshfallItemSpec& Item = Items.Add_GetRef(AshfallTests::Item(Id, Id, 0, 0));
		Item.Tags = { TEXT("t") };
	}
	const TArray<FAshfallCraftIngredient> Hundred = { { TEXT("tag"), TEXT("t"), 100 } };
	TestFalse(TEXT("short-circuits"), FAshfallIngredientAllocator::TryAllocate(Hundred, Items, [](FName) { return 1; }, Out));
	return true;
}

// ==== SteadyHandsCraftTests. Not ported: DataGivesTheGripAHandsOnJob... audio/voice/order-voice asserts (clip assets; the recipe
// and weapon data asserts are ported), ScatterGrowsUnderRapidFireAndTheFirstShotIsUnchanged (WeaponFeel, combat),
// OrderStagesWithAndWithoutABenchJob, APoorGroupAsksForOneMoreString..., TheBenchBuiltGripIsTestedFromTheRangeFiringLine
// (FieldOrderProgress), BenchAndHandMadeDialogueConditions (GameSession quest state), NoOpener/AMissingAssemblyRecipe/
// AnOpenerWithoutTheRecipeAsset (CraftingSession.BenchPresent and the bench scene), SessionRefusesTheWeaponWhileOnTheBench
// (CraftingSession/PlayerCombat), FabricatorOffersOnlyBuildByHandForAHandsOnSchematic (UI). ====

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingDataGivesTheGripAHandsOnJob, "Ashfall.Crafting.DataGivesTheGripAHandsOnJobAndThePistolItsRoughness", AshfallTests::Flags)
bool FAshfallCraftingDataGivesTheGripAHandsOnJob::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	TestEqualSensitive(TEXT("grip job"), D.FindRecipe(GripRecipe)->Assembly, FString(TEXT("assembly_grip_stabilised_pistol")));
	TArray<FString> Jobs;
	for (const FAshfallCraftRecipe& R : D.Recipes) if (!R.Assembly.IsEmpty()) Jobs.Add(R.Id);
	TestTrue(TEXT("hand-made recipes"), SameSet(Jobs, { GripRecipe, TEXT("recipe_field_vest"), TEXT("recipe_field_vest_service"), TEXT("recipe_alloy_plate"), TEXT("recipe_wound_coil"),
		TEXT("recipe_charge_cell_core"), TEXT("recipe_barrel_bored_alloy"), TEXT("recipe_cell_salvaged_capacitor"), TEXT("recipe_field_helmet"), TEXT("recipe_rifle_precision_barrel") }));
	const FAshfallWeaponStats& P = D.FindWeapon(Pistol)->Stats;
	TestTrue(TEXT("pistol roughness"), P.Sway > 0 && P.SideKick > 0 && P.Recovery > FAshfallWeaponHandlingRules::DefaultRecoverySeconds && P.ScatterGrowth > 0);
	const FAshfallWeaponStats& R = D.FindWeapon(TEXT("weapon_field_rifle"))->Stats;
	TestTrue(TEXT("rifle feel unchanged"), R.Sway == 0 && R.SideKick == 0 && R.Recovery == 0 && R.ScatterGrowth == 0);
	const FAshfallCraftModifier* Grip = D.FindModifierByItem(N(GripItem));
	const FAshfallCraftEffect* Recoil = Grip->Effects.FindByPredicate([](const FAshfallCraftEffect& E) { return E.Stat == TEXT("recoil"); });
	TestEqual(TEXT("by quality"), Recoil->ByQuality, TArray<float>({ -5.f, -7.f, -10.f }));
	for (const FAshfallCraftEffect& E : Grip->Effects) TestEqual(*E.Stat, E.ByQuality.Num(), 3);
	for (const TCHAR* Id : { TEXT("sway"), TEXT("sideKick"), TEXT("recovery"), TEXT("scatterGrowth") }) TestNotNull(Id, D.Stat(Id));
	TestEqual(TEXT("rattle clips"), D.RattleClips.Num(), 3);
	TestEqual(TEXT("damper clips"), D.DamperClips.Num(), 4);
	TestEqual(TEXT("first-shot recoil"), P.Recoil, 38.f);
	TestEqual(TEXT("first-shot spread"), P.Spread, 4.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingBeginReservesTheInputs, "Ashfall.Crafting.BeginReservesTheInputsOnTheBenchAndTakesThePistol", AshfallTests::Flags)
bool FAshfallCraftingBeginReservesTheInputs::RunTest(const FString& Parameters)
{
	FBench Run;
	GiveGripParts(*this, Run.P());
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 1 } });
	FString Why;
	TestTrue(*Why, Run.M().CanBeginAssembly(GripRecipe, Station, Why));
	const FAshfallAssemblyTicket* Ticket = Run.M().BeginAssembly(GripRecipe, Station, Why);
	if (!TestNotNull(*Why, Ticket)) return false;
	TestEqualSensitive(TEXT("weapon"), Ticket->WeaponId, FString(Pistol));
	TestFalse(TEXT("new"), Ticket->bResumed);
	TestTrue(TEXT("inputs"), SameMap(Inputs(*Ticket), TMap<FName, int32>({ { N(Broken), 1 }, { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } })));
	TestEqual(TEXT("servo out"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))), 0);
	TestEqual(TEXT("nanites out"), Run.P().Quantity(N(TEXT("nanite_residue"))), 0);
	TestEqual(TEXT("spare alloy"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 1);
	TestEqual(TEXT("tool not reserved"), Run.P().Quantity(N(TEXT("field_toolkit"))), 1);
	TestTrue(TEXT("on bench"), Run.M().OnBench(Pistol));
	TestTrue(TEXT("same ticket"), Run.M().OpenTicket() == Ticket);
	TestFalse(TEXT("timer"), Run.M().CanCraftOnTimer(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("on_bench"), Why, FString(TEXT("on_bench")));
	TestFalse(TEXT("try craft"), Run.M().TryCraft(GripRecipe, Station, Why));
	GiveGripParts(*this, Run.P());
	TestTrue(TEXT("resumed"), Run.M().BeginAssembly(GripRecipe, Station, Why) == Ticket);
	TestEqualSensitive(TEXT("resumed reason"), Why, FString(TEXT("resumed")));
	TestTrue(TEXT("resumed flag"), Ticket->bResumed);
	Give(*this, Run.P(), { { N(TEXT("barrel_bored_alloy")), 1 } });
	TestFalse(TEXT("fit"), Run.M().CanFit(Pistol, N(TEXT("barrel_bored_alloy")), Why, Station));
	TestEqualSensitive(TEXT("fit on_bench"), Why, FString(TEXT("on_bench")));
	TestFalse(TEXT("remove"), Run.M().TryRemove(Pistol, TEXT("grip"), Why));
	TestEqualSensitive(TEXT("remove on_bench"), Why, FString(TEXT("on_bench")));
	TestFalse(TEXT("repair"), Run.M().CanFieldRepair(Pistol, Why));
	TestEqualSensitive(TEXT("repair on_bench"), Why, FString(TEXT("on_bench")));
	TestFalse(TEXT("overhaul"), Run.M().CanOverhaul(Pistol, Station, Why));
	TestEqualSensitive(TEXT("overhaul on_bench"), Why, FString(TEXT("on_bench")));
	TestTrue(TEXT("condition words"), FAshfallCraftingText::ConditionReason(TEXT("on_bench"), &Run.M(), &Run.M().Loadout()).Contains(TEXT("on the bench")));
	TestTrue(TEXT("hand words"), FAshfallCraftingText::Reason(TEXT("hand_made_first"), &Run.M(), Run.M().Recipe(GripRecipe)).Contains(TEXT("by hand")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCompleteFitsTheGrip, "Ashfall.Crafting.CompleteFitsTheGripAtItsQualityAndUnlocksTheTimer", AshfallTests::Flags)
bool FAshfallCraftingCompleteFitsTheGrip::RunTest(const FString& Parameters)
{
	FBench Run;
	GiveGripParts(*this, Run.P());
	FString Why;
	TestTrue(TEXT("needs hand made"), Run.M().NeedsHandMade(GripRecipe));
	TestFalse(TEXT("try craft"), Run.M().TryCraft(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("hand_made_first"), Why, FString(TEXT("hand_made_first")));
	TestFalse(TEXT("begin craft"), Run.M().BeginCraft(GripRecipe, Station, 0, Why));
	TestEqualSensitive(TEXT("hand_made_first 2"), Why, FString(TEXT("hand_made_first")));
	TestFalse(TEXT("timer"), Run.M().CanCraftOnTimer(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("hand_made_first 3"), Why, FString(TEXT("hand_made_first")));
	TestTrue(*(Why + TEXT(": order stages still see a craftable recipe")), Run.M().CanCraft(GripRecipe, Station, Why));
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	const int32 Xp = Run.Character->Experience();
	const FAshfallAssemblyResult Fine = Result(EAshfallCraftQuality::Fine, { { N(TEXT("copper_filament")), 1 } });
	TestTrue(*Why, Run.M().CompleteAssembly(&Fine, Why));
	TestTrue(TEXT("closed"), Run.M().OpenTicket() == nullptr);
	TestFalse(TEXT("off the bench"), Run.M().OnBench(Pistol));
	TestEqual(TEXT("fitted"), Run.M().Loadout().Fitted(TEXT("grip")), N(GripItem));
	TestEqual(TEXT("fine"), int32(Run.M().Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Fine));
	TestEqual(TEXT("never in the pack"), Run.P().Quantity(N(GripItem)), 0);
	TestEqual(TEXT("by-product"), Run.P().Quantity(N(TEXT("copper_filament"))), 1);
	TestEqual(TEXT("inputs used"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))) + Run.P().Quantity(N(TEXT("scrap_alloy"))) + Run.P().Quantity(N(TEXT("nanite_residue"))), 0);
	TestEqual(TEXT("38 - 10"), Run.M().Loadout().Stats().Recoil, 28.f, .001f);
	TestEqual(TEXT("count"), Run.M().CraftCount(GripRecipe), 1);
	TestTrue(TEXT("hand made"), Run.M().HandMade(GripRecipe));
	TestTrue(TEXT("fitted flag"), Run.M().LastAssemblyFitted());
	TestEqual(TEXT("xp"), Run.Character->Experience(), Xp + Run.M().Recipe(GripRecipe)->CraftXp);
	TestNotNull(TEXT("award"), Run.M().LastAward());
	TestTrue(TEXT("finished at bench"), Run.M().FinishedAtBench(GripRecipe));
	GiveGripParts(*this, Run.P());
	TestTrue(TEXT("still by hand"), Run.M().NeedsHandMade(GripRecipe));
	TestFalse(TEXT("no timer"), Run.M().BeginCraft(GripRecipe, Station, 0, Why));
	TestEqualSensitive(TEXT("hand_made_first 4"), Why, FString(TEXT("hand_made_first")));
	TestFalse(TEXT("no timer 2"), Run.M().CanCraftOnTimer(GripRecipe, Station, Why));
	TestNotNull(*(TEXT("Build by hand again: ") + Why), Run.M().BeginAssembly(GripRecipe, Station, Why));
	FString Saved;
	const FAshfallCraftingState State = RoundTrip(*this, Run.M().Capture(), &Saved);
	TestTrue(TEXT("benchFinished saved"), Saved.Contains(TEXT("benchFinished")));
	FBench Reloaded;
	Reloaded.M().Restore(&State);
	TestTrue(TEXT("reloaded finished"), Reloaded.M().FinishedAtBench(GripRecipe));
	FBench Older;
	const FAshfallCraftingState OldState = ParseState(*this, TEXT("{\"known\":[\"recipe_grip_stabilised_pistol\"],\"crafted\":[{\"id\":\"recipe_grip_stabilised_pistol\",\"count\":1}],\"crafts\":1}"));
	Older.M().Restore(&OldState);
	TestTrue(TEXT("old timer craft counts as hand made"), Older.M().HandMade(GripRecipe));
	TestFalse(TEXT("never finished at the bench"), Older.M().FinishedAtBench(GripRecipe));
	TestFalse(TEXT("no timer from it"), Older.M().CanCraftOnTimer(GripRecipe, Station, Why));
	const TArray<FName> None;
	TestTrue(*Why, Run.M().AbandonAssembly(&None, Why));
	TestFalse(TEXT("nothing open"), Run.M().CompleteAssembly(&Fine, Why));
	TestEqualSensitive(TEXT("no_job"), Why, FString(TEXT("no_job")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCompleteReplacesAnotherGrip, "Ashfall.Crafting.CompleteReplacesAnotherGripAndKeepsItsQuality", AshfallTests::Flags)
bool FAshfallCraftingCompleteReplacesAnotherGrip::RunTest(const FString& Parameters)
{
	FBench Run;
	FString Why;
	Give(*this, Run.P(), { { N(TEXT("grip_gyro_braced")), 1 } });
	TestTrue(*Why, Run.M().TryFit(N(TEXT("grip_gyro_braced")), Why));
	GiveGripParts(*this, Run.P());
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	const FAshfallAssemblyResult Rough = Result(EAshfallCraftQuality::Rough);
	TestTrue(*Why, Run.M().CompleteAssembly(&Rough, Why));
	TestEqual(TEXT("grip"), Run.M().Loadout().Fitted(TEXT("grip")), N(GripItem));
	TestEqual(TEXT("rough"), int32(Run.M().Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Rough));
	TestEqual(TEXT("gyro back"), Run.P().Quantity(N(TEXT("grip_gyro_braced"))), 1);
	TestTrue(*Why, Run.M().TryRemove(TEXT("grip"), Why));
	TestEqual(TEXT("carried rough"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Rough), 1);
	TestEqual(TEXT("no standard"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Standard), 0);
	TestTrue(*Why, Run.M().TryFit(N(GripItem), Why));
	TestEqual(TEXT("rough again"), int32(Run.M().Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Rough));
	TestEqual(TEXT("recoil 33"), Run.M().Loadout().Stats().Recoil, 33.f, .001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAbandonReturnsThePistol, "Ashfall.Crafting.AbandonReturnsThePistolAndWhatWasNotSpent", AshfallTests::Flags)
bool FAshfallCraftingAbandonReturnsThePistol::RunTest(const FString& Parameters)
{
	FBench Run;
	GiveGripParts(*this, Run.P());
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	const TArray<FName> Spent = { N(TEXT("scrap_alloy")), N(TEXT("nanite_residue")), N(TEXT("nanite_residue")), N(TEXT("not_an_input")) };
	TestTrue(*Why, Run.M().AbandonAssembly(&Spent, Why));
	TestTrue(TEXT("closed"), Run.M().OpenTicket() == nullptr);
	TestFalse(TEXT("free"), Run.M().OnBench(Pistol));
	TestEqual(TEXT("servo back"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))), 1);
	TestEqual(TEXT("one alloy back"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 1);
	TestEqual(TEXT("nanites spent"), Run.P().Quantity(N(TEXT("nanite_residue"))), 0);
	TestEqual(TEXT("pistol back"), Run.P().Quantity(N(Broken)), 1);
	TestEqual(TEXT("not crafted"), Run.M().CraftCount(GripRecipe), 0);
	TestFalse(TEXT("not hand made"), Run.M().HandMade(GripRecipe));
	TestFalse(TEXT("nothing to abandon"), Run.M().AbandonAssembly(nullptr, Why));
	TestEqualSensitive(TEXT("no_job"), Why, FString(TEXT("no_job")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTheBenchNeedsThePistol, "Ashfall.Crafting.TheBenchNeedsThePistolTheToolkitAndThePartsToStart", AshfallTests::Flags)
bool FAshfallCraftingTheBenchNeedsThePistol::RunTest(const FString& Parameters)
{
	FBench Run;
	FString Why;
	TestFalse(TEXT("nothing"), Run.M().CanBeginAssembly(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("missing_ingredients"), Why, FString(TEXT("missing_ingredients")));
	GiveGripParts(*this, Run.P());
	Run.bPistol = false;
	TestFalse(TEXT("no pistol"), Run.M().CanBeginAssembly(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("missing_weapon"), Why, FString(TEXT("missing_weapon")));
	Run.bPistol = true;
	Give(*this, Run.P(), { { N(TEXT("field_toolkit")), -Run.P().Quantity(N(TEXT("field_toolkit"))) } });
	TestFalse(TEXT("no toolkit"), Run.M().CanBeginAssembly(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("missing_tool"), Why, FString(TEXT("missing_tool")));
	const FAshfallCraftRecipe* NoJob = Shipped().Recipes.FindByPredicate([](const FAshfallCraftRecipe& R) { return R.Assembly.IsEmpty(); });
	TestFalse(TEXT("no job"), Run.M().CanBeginAssembly(NoJob->Id, Station, Why));
	TestEqualSensitive(TEXT("no_assembly"), Why, FString(TEXT("no_assembly")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSaveRoundTripWithAnOpenTicket, "Ashfall.Crafting.SaveRoundTripWithAnOpenTicketAndOlderSaves", AshfallTests::Flags)
bool FAshfallCraftingSaveRoundTripWithAnOpenTicket::RunTest(const FString& Parameters)
{
	FBench Run;
	GiveGripParts(*this, Run.P());
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	Run.M().AssemblyStageId = TEXT("s3");
	Run.M().AssemblyStageLabel = TEXT("Process the parts");
	const FAshfallCraftingState State = RoundTrip(*this, Run.M().Capture());
	FBench Copy;
	Copy.M().Restore(&State);
	const FAshfallAssemblyTicket* T = Copy.M().OpenTicket();
	if (!TestNotNull(TEXT("ticket"), T)) return false;
	TestTrue(TEXT("resumed"), T->bResumed);
	TestEqualSensitive(TEXT("recipe"), T->RecipeId, FString(GripRecipe));
	TestEqualSensitive(TEXT("weapon"), T->WeaponId, FString(Pistol));
	TestEqualSensitive(TEXT("station"), T->StationId, FString(Station));
	int32 Sum = 0;
	for (const FAshfallItemStack& S : T->Inputs) Sum += S.Quantity;
	TestEqual(TEXT("six inputs"), Sum, 6);
	TestEqual(TEXT("nothing waits"), T->Waiting.Num(), 0);
	TestEqualSensitive(TEXT("label"), Copy.M().AssemblyStageLabel, FString(TEXT("Process the parts")));
	TestTrue(TEXT("on bench"), Copy.M().OnBench(Pistol));
	// C#: the save file carries the bench blob (WardSaveData.benchJob, the session's); the crafting rows carry the ticket.
	TestEqualSensitive(TEXT("bench row"), State.Bench.IsSet() ? State.Bench->RecipeId : FString(), FString(GripRecipe));
	const FAshfallAssemblyResult Fine = Result(EAshfallCraftQuality::Fine);
	TestTrue(*Why, Copy.M().CompleteAssembly(&Fine, Why));
	TestTrue(*Why, Copy.M().TryRemove(TEXT("grip"), Why));
	const FAshfallCraftingState After = RoundTrip(*this, Copy.M().Capture());
	FAshfallCraftingModel Third(Data(), City().Items, Copy.P(), [] { return true; });
	Third.Restore(&After);
	TestTrue(TEXT("hand made"), Third.HandMade(GripRecipe));
	TestTrue(TEXT("no ticket"), Third.OpenTicket() == nullptr);
	TestEqual(TEXT("carried fine"), Third.CarriedQuality(N(GripItem), EAshfallCraftQuality::Fine), 1);
	TestTrue(*Why, Third.TryFit(N(GripItem), Why));
	TestEqual(TEXT("fitted fine"), int32(Third.Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Fine));
	const FAshfallCraftingState Fitted = RoundTrip(*this, Third.Capture());
	FAshfallCraftingModel Fourth(Data(), City().Items, Copy.P(), [] { return true; });
	Fourth.Restore(&Fitted);
	TestEqual(TEXT("fourth fine"), int32(Fourth.Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Fine));
	TestEqual(TEXT("fourth recoil"), Fourth.Loadout().Stats().Recoil, 28.f, .001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingOlderSavesLoadUnchanged, "Ashfall.Crafting.OlderSavesLoadUnchanged", AshfallTests::Flags)
bool FAshfallCraftingOlderSavesLoadUnchanged::RunTest(const FString& Parameters)
{
	FBench Run;
	const FAshfallCraftingState Old = ParseState(*this, TEXT("{\"known\":[\"recipe_grip_stabilised_pistol\"],\"crafted\":[{\"id\":\"recipe_grip_stabilised_pistol\",\"count\":1}],\"crafts\":1,\"weapons\":[{\"weaponId\":\"weapon_scrap_pistol\",\"fitted\":[{\"slot\":\"grip\",\"itemId\":\"grip_stabilised_pistol\"}],\"conditionVersion\":1,\"durability\":90,\"maxDurability\":100,\"repairs\":0}]}"));
	TestEqual(TEXT("nothing skipped"), Run.M().Restore(&Old).Num(), 0);
	TestTrue(TEXT("no ticket"), Run.M().OpenTicket() == nullptr);
	TestEqual(TEXT("standard"), int32(Run.M().Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Standard));
	TestEqual(TEXT("recoil 31"), Run.M().Loadout().Stats().Recoil, 31.f, .001f);
	TestTrue(TEXT("keeps its timer record"), Run.M().HandMade(GripRecipe));
	FBench Fresh;
	const FAshfallCraftingState Never = ParseState(*this, TEXT("{\"known\":[\"recipe_grip_stabilised_pistol\"],\"crafts\":0}"));
	Fresh.M().Restore(&Never);
	TestTrue(TEXT("by hand first"), Fresh.M().NeedsHandMade(GripRecipe));
	TestTrue(TEXT("no ticket 2"), Fresh.M().OpenTicket() == nullptr);
	FBench Odd;
	FAshfallCraftingState Bad;
	Bad.HandMade = TArray<FString>();
	FAshfallBenchTicketState Bench;
	Bench.RecipeId = TEXT("recipe_gone");
	Bench.WeaponId = Pistol;
	Bad.Bench = Bench;
	const TArray<FString> Skipped = Odd.M().Restore(&Bad);
	TestTrue(TEXT("dropped"), Odd.M().OpenTicket() == nullptr);
	TestTrue(TEXT("reported"), Skipped.Contains(TEXT("recipe_gone")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingCarriedQualityFollowsThePack, "Ashfall.Crafting.CarriedQualityFollowsThePack", AshfallTests::Flags)
bool FAshfallCraftingCarriedQualityFollowsThePack::RunTest(const FString& Parameters)
{
	FBench Run;
	GiveGripParts(*this, Run.P());
	FString Why;
	Run.M().BeginAssembly(GripRecipe, Station, Why);
	Run.bPistol = false; // the part cannot be fitted: it goes to the pack at its quality
	const FAshfallAssemblyResult Fine = Result(EAshfallCraftQuality::Fine);
	TestTrue(*Why, Run.M().CompleteAssembly(&Fine, Why));
	TestFalse(TEXT("packed"), Run.M().LastAssemblyFitted());
	TestEqual(TEXT("one"), Run.P().Quantity(N(GripItem)), 1);
	TestEqual(TEXT("fine"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Fine), 1);
	Give(*this, Run.P(), { { N(GripItem), 1 } });
	TestEqual(TEXT("standard"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Standard), 1);
	TestEqual(TEXT("best fine"), int32(Run.M().BestCarried(N(GripItem))), int32(EAshfallCraftQuality::Fine));
	Give(*this, Run.P(), { { N(GripItem), -1 } });
	TestEqual(TEXT("fine kept"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Fine), 1);
	TestEqual(TEXT("standard gone"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Standard), 0);
	Give(*this, Run.P(), { { N(GripItem), -1 } });
	TestEqual(TEXT("fine gone"), Run.M().CarriedQuality(N(GripItem), EAshfallCraftQuality::Fine), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingQualityScalesEffects, "Ashfall.Crafting.QualityScalesEffectsForFittedAndPreviewedMods", AshfallTests::Flags)
bool FAshfallCraftingQualityScalesEffects::RunTest(const FString& Parameters)
{
	const FAshfallCraftWeapon& W = *Shipped().FindWeapon(Pistol);
	const FAshfallCraftModifier* Grip = Shipped().FindModifierByItem(N(GripItem));
	auto R = [&W, Grip](EAshfallCraftQuality Q) { return FAshfallWeaponLoadout::Compute(W, TArray<FAshfallWeaponLoadout::FModQuality>({ { Grip, Q } })).Recoil; };
	TestEqual(TEXT("rough"), R(EAshfallCraftQuality::Rough), 33.f, .001f);
	TestEqual(TEXT("standard"), R(EAshfallCraftQuality::Standard), 31.f, .001f);
	TestEqual(TEXT("fine"), R(EAshfallCraftQuality::Fine), 28.f, .001f);
	TestEqual(TEXT("old overload is Standard"), FAshfallWeaponLoadout::Compute(W, TArray<const FAshfallCraftModifier*>({ Grip })).Recoil, 31.f, .001f);
	FAshfallCraftModifier Plain;
	Plain.Id = TEXT("m");
	Plain.ItemId = N(TEXT("x"));
	Plain.Slot = TEXT("grip");
	Plain.WeaponIds = { Pistol };
	Plain.Effects = { { TEXT("damage"), TEXT("add"), 4 } };
	TestEqual(TEXT("rough scale"), FAshfallWeaponLoadout::EffectValue(&Plain, Plain.Effects[0], EAshfallCraftQuality::Rough), 3.f, 1e-4f);
	TestEqual(TEXT("fine scale"), FAshfallWeaponLoadout::EffectValue(&Plain, Plain.Effects[0], EAshfallCraftQuality::Fine), 5.f, 1e-4f);
	Plain.QualityScale = { .5f, 1, 2 };
	TestEqual(TEXT("own scale"), FAshfallWeaponLoadout::EffectValue(&Plain, Plain.Effects[0], EAshfallCraftQuality::Fine), 8.f, 1e-4f);
	FBench Run;
	TestEqual(TEXT("preview fine"), Run.M().Loadout().Preview(TEXT("grip"), N(GripItem), EAshfallCraftQuality::Fine).Recoil, 28.f, .001f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingHandlingBareAndGripped, "Ashfall.Crafting.HandlingBareAndGrippedAtEachQuality", AshfallTests::Flags)
bool FAshfallCraftingHandlingBareAndGripped::RunTest(const FString& Parameters)
{
	FBench Run;
	const FAshfallWeaponHandling Bare = Run.M().HandlingFor(Pistol);
	const FAshfallWeaponHandling Rough = Run.M().HandlingFor(Pistol, N(GripItem), EAshfallCraftQuality::Rough);
	const FAshfallWeaponHandling Std = Run.M().HandlingFor(Pistol, N(GripItem));
	const FAshfallWeaponHandling Fine = Run.M().HandlingFor(Pistol, N(GripItem), EAshfallCraftQuality::Fine);
	TestEqual(TEXT("bare kick"), Bare.Kick, 38 * FAshfallWeaponHandlingRules::KickDegreesPerPoint, 1e-4f);
	TestEqual(TEXT("bare sway"), Bare.Sway, 1.2f, 1e-4f);
	TestEqual(TEXT("bare recovery"), Bare.Recovery, .34f, 1e-4f);
	const TPair<const FAshfallWeaponHandling*, const TCHAR*> All[] = { { &Rough, TEXT("Rough") }, { &Std, TEXT("Standard") }, { &Fine, TEXT("Fine") } };
	for (const TPair<const FAshfallWeaponHandling*, const TCHAR*>& H : All)
	{
		TestTrue(H.Value, H.Key->Kick < Bare.Kick && H.Key->Sway < Bare.Sway && H.Key->SideStep < Bare.SideStep && H.Key->Recovery < Bare.Recovery && H.Key->ScatterGrowth < Bare.ScatterGrowth);
	}
	TestTrue(TEXT("sway order"), Rough.Sway > Std.Sway && Std.Sway > Fine.Sway);
	TestTrue(TEXT("kick order"), Rough.Kick > Std.Kick && Std.Kick > Fine.Kick);
	TestTrue(TEXT("standard halves roughness"), Std.Sway < Bare.Sway / 2 && Std.SideStep < Bare.SideStep / 2 && Std.ScatterGrowth < Bare.ScatterGrowth / 2);
	TestTrue(TEXT("default recovery"), Std.Recovery <= FAshfallWeaponHandlingRules::DefaultRecoverySeconds + 1e-4f);
	TestTrue(TEXT("bare overshoots"), FAshfallWeaponHandlingRules::OvershootFraction(Bare.Recovery) > 0);
	TestEqual(TEXT("gripped settles"), FAshfallWeaponHandlingRules::OvershootFraction(Std.Recovery), 0.f);
	Give(*this, Run.P(), { { N(GripItem), 1 } });
	FString Why;
	TestTrue(*Why, Run.M().TryFit(N(GripItem), Why));
	TestEqual(TEXT("fitted"), Run.M().HandlingFor(Pistol).Sway, Std.Sway, 1e-4f);
	TestEqual(TEXT("without"), Run.M().HandlingWithout(Pistol, TEXT("grip")).Sway, Bare.Sway, 1e-4f);
	const FAshfallWeaponHandling Rifle = Run.M().HandlingFor(TEXT("weapon_field_rifle"));
	TestTrue(TEXT("rifle smooth"), Rifle.Sway == 0 && Rifle.SideStep == 0 && Rifle.ScatterGrowth == 0);
	TestEqual(TEXT("rifle recovery"), Rifle.Recovery, FAshfallWeaponHandlingRules::DefaultRecoverySeconds);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTheWeaponOnTheBenchCannotBeUnequipped, "Ashfall.Crafting.TheWeaponOnTheBenchCannotBeUnequippedSwappedOrMoved", AshfallTests::Flags)
bool FAshfallCraftingTheWeaponOnTheBenchCannotBeUnequipped::RunTest(const FString& Parameters)
{
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items);
	FAshfallCharacterModel Character(Chars(), *Pack);
	FString Why;
	TestTrue(*Why, Character.TryGrantEquipped(N(TEXT("scrap_pistol")), TEXT("secondary"), Why));
	FAshfallCraftingModel Model(Data(), City().Items, *Pack, [] { return false; }, FString(), &Character);
	Model.Unlock(GripRecipe);
	Character.SlotLocked = Model.SlotLockFor(&Character);
	TestTrue(TEXT("free before"), Character.SlotLocked(TEXT("secondary")).IsEmpty());
	GiveGripParts(*this, *Pack);
	TestNotNull(*Why, Model.BeginAssembly(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("bench state"), Model.BenchStateFor(Pistol), FString(TEXT("On Brann's bench")));
	TestFalse(TEXT("unequip"), Character.TryUnequip(TEXT("secondary"), Why));
	TestTrue(*Why, Why.Contains(TEXT("on the bench")));
	TestFalse(TEXT("move"), Character.TryMove(TEXT("secondary"), TEXT("primary"), Why));
	TestTrue(*Why, Why.Contains(TEXT("on the bench")));
	TestFalse(TEXT("swap"), Character.TryEquip(N(TEXT("scrap_pistol")), TEXT("secondary"), Why));
	TestTrue(*Why, Why.Contains(TEXT("on the bench")));
	TestEqual(TEXT("still equipped"), Character.Equipped(TEXT("secondary")), N(TEXT("scrap_pistol")));
	TestTrue(*Why, Model.AbandonAssembly(nullptr, Why));
	TestTrue(TEXT("no state"), Model.BenchStateFor(Pistol).IsEmpty());
	TestTrue(TEXT("free after"), Character.SlotLocked(TEXT("secondary")).IsEmpty());
	if (Pack->Quantity(N(TEXT("scrap_pistol"))) > 0) Give(*this, *Pack, { { N(TEXT("scrap_pistol")), -Pack->Quantity(N(TEXT("scrap_pistol"))) } });
	TestTrue(*Why, Character.TryUnequip(TEXT("secondary"), Why));
	Character.SlotLocked = nullptr;
	return true;
}

// ==== SteadyHandsTwoVisitTests. Not ported: DonorHousingWaitsWhileTheSidearmTravels..., TheBenchPausesAtTheServo... (bench
// prefab and AssemblySession), and the AssemblyRecipe asset half of TheGripsLaterInputsAreNeededFromTheServoStage. ====

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTheGripsLaterInputs, "Ashfall.Crafting.TheGripsLaterInputsAreNeededFromTheServoStage", AshfallTests::Flags)
bool FAshfallCraftingTheGripsLaterInputs::RunTest(const FString& Parameters)
{
	const FAshfallCraftRecipe& Recipe = *Shipped().FindRecipe(GripRecipe);
	TArray<FString> Early, Stages;
	for (const FAshfallCraftIngredient& I : Recipe.Inputs)
	{
		if (I.Stage.IsEmpty()) Early.Add(I.Id);
		else Stages.AddUnique(I.Stage);
	}
	TestEqual(TEXT("only the broken pistol from the start"), Early, TArray<FString>({ Broken }));
	TestEqual(TEXT("s2"), Stages, TArray<FString>({ TEXT("s2") }));
	FBench Run;
	Give(*this, Run.P(), { { N(Broken), 1 } });
	FString Why;
	TestFalse(TEXT("timer needs every input"), Run.M().CanCraft(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("missing_ingredients"), Why, FString(TEXT("missing_ingredients")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTheJobOpensWithTheBrokenPistol, "Ashfall.Crafting.TheJobOpensWithTheBrokenPistolAndWaitsForTheRest", AshfallTests::Flags)
bool FAshfallCraftingTheJobOpensWithTheBrokenPistol::RunTest(const FString& Parameters)
{
	FBench Run;
	FString Why;
	TestFalse(TEXT("nothing"), Run.M().CanBeginAssembly(GripRecipe, Station, Why));
	TestEqualSensitive(TEXT("missing_ingredients"), Why, FString(TEXT("missing_ingredients")));
	const FString Words = FAshfallCraftingText::Reason(Why, &Run.M(), Run.M().Recipe(GripRecipe));
	TestTrue(*Words, Words.Contains(TEXT("Broken")) && !Words.Contains(TEXT("servo")));
	Give(*this, Run.P(), { { N(Broken), 1 }, { N(TEXT("scrap_alloy")), 2 } });
	TestTrue(*Why, Run.M().CanBeginAssembly(GripRecipe, Station, Why));
	const FAshfallAssemblyTicket* Ticket = Run.M().BeginAssembly(GripRecipe, Station, Why);
	if (!TestNotNull(*Why, Ticket)) return false;
	TestTrue(TEXT("only the pistol"), SameMap(Inputs(*Ticket), TMap<FName, int32>({ { N(Broken), 1 } })));
	TestEqual(TEXT("waiting"), Ticket->Waiting, TArray<FString>({ TEXT("s2") }));
	TArray<FString> Waiting;
	for (const FAshfallCraftIngredient& I : Run.M().AssemblyWaitingFor()) Waiting.Add(I.Id);
	TestEqual(TEXT("waiting for"), Waiting, TArray<FString>({ TEXT("component:servo"), TEXT("scrap_alloy"), TEXT("nanite:tier1") }));
	TestEqual(TEXT("pistol out"), Run.P().Quantity(N(Broken)), 0);
	TestEqual(TEXT("alloy stays"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 2);
	TestTrue(TEXT("on bench"), Run.M().OnBench(Pistol));
	const FAshfallAssemblyResult Standard = Result(EAshfallCraftQuality::Standard);
	TestFalse(TEXT("waits"), Run.M().CompleteAssembly(&Standard, Why));
	TestEqualSensitive(TEXT("waiting_inputs"), Why, FString(TEXT("waiting_inputs")));
	TestTrue(TEXT("words"), FAshfallCraftingText::Reason(Why, &Run.M(), Run.M().Recipe(GripRecipe)).Contains(TEXT("waiting for")));
	TestFalse(TEXT("top up"), Run.M().TopUpAssembly(Why));
	TestEqualSensitive(TEXT("missing"), Why, FString(TEXT("missing_ingredients")));
	TestEqual(TEXT("alloy unmoved"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 2);
	TestEqual(TEXT("three wait"), Run.M().AssemblyWaitingFor().Num(), 3);
	const FString Text = FAshfallCraftingText::WaitingText(&Run.M(), Run.M().AssemblyWaitingFor());
	TestTrue(*Text, Text.Contains(TEXT("0/1")) && Text.Contains(TEXT("2/2")) && Text.Contains(TEXT("0/2")));
	TestTrue(TEXT("stage not due"), Run.M().TopUpAssembly(Why, [](const FString& S) { return S == TEXT("s9"); }));
	Give(*this, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("nanite_residue")), 3 } });
	TestTrue(*Why, Run.M().TopUpAssembly(Why));
	TestEqual(TEXT("nothing waits"), Run.M().AssemblyWaitingFor().Num(), 0);
	TestEqual(TEXT("ticket waits for nothing"), Run.M().OpenTicket()->Waiting.Num(), 0);
	TestTrue(TEXT("all on the bench"), SameMap(Inputs(*Run.M().OpenTicket()), TMap<FName, int32>({ { N(Broken), 1 }, { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } })));
	TestEqual(TEXT("servo out"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))), 0);
	TestEqual(TEXT("one nanite left"), Run.P().Quantity(N(TEXT("nanite_residue"))), 1);
	TestEqual(TEXT("alloy out"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("toolkit kept"), Run.P().Quantity(N(TEXT("field_toolkit"))), 1);
	TestTrue(TEXT("nothing left to wait for"), Run.M().TopUpAssembly(Why));
	const FAshfallAssemblyResult Fine = Result(EAshfallCraftQuality::Fine);
	TestTrue(*Why, Run.M().CompleteAssembly(&Fine, Why));
	TestEqual(TEXT("fitted"), Run.M().Loadout().Fitted(TEXT("grip")), N(GripItem));
	TestEqual(TEXT("reserved used"), Run.P().Quantity(N(Broken)) + Run.P().Quantity(N(TEXT("droid_servo_damaged"))) + Run.P().Quantity(N(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("spare nanite"), Run.P().Quantity(N(TEXT("nanite_residue"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingBeginTakesEverythingAtOnce, "Ashfall.Crafting.BeginTakesEverythingAtOnceWhenItIsAllThere", AshfallTests::Flags)
bool FAshfallCraftingBeginTakesEverythingAtOnce::RunTest(const FString& Parameters)
{
	FBench Run;
	Give(*this, Run.P(), { { N(Broken), 1 } });
	GiveLateParts(*this, Run.P());
	FString Why;
	const FAshfallAssemblyTicket* Ticket = Run.M().BeginAssembly(GripRecipe, Station, Why);
	if (!TestNotNull(*Why, Ticket)) return false;
	TestEqual(TEXT("nothing waits"), Ticket->Waiting.Num(), 0);
	TestEqual(TEXT("nothing waiting for"), Run.M().AssemblyWaitingFor().Num(), 0);
	int32 Sum = 0;
	for (const FAshfallItemStack& S : Ticket->Inputs) Sum += S.Quantity;
	TestEqual(TEXT("six"), Sum, 6);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAbandonReturnsWhatWasReservedOnly, "Ashfall.Crafting.AbandonReturnsWhatWasReservedOnly", AshfallTests::Flags)
bool FAshfallCraftingAbandonReturnsWhatWasReservedOnly::RunTest(const FString& Parameters)
{
	FBench Run;
	Give(*this, Run.P(), { { N(Broken), 1 } });
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	const TArray<FName> Spent = { N(TEXT("scrap_alloy")), N(TEXT("nanite_residue")) };
	TestTrue(*Why, Run.M().AbandonAssembly(&Spent, Why));
	TestTrue(TEXT("closed"), Run.M().OpenTicket() == nullptr);
	TestFalse(TEXT("free"), Run.M().OnBench(Pistol));
	TestEqual(TEXT("nothing waits"), Run.M().AssemblyWaitingFor().Num(), 0);
	TestEqual(TEXT("pistol back"), Run.P().Quantity(N(Broken)), 1);
	TestEqual(TEXT("no alloy invented"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("no nanites invented"), Run.P().Quantity(N(TEXT("nanite_residue"))), 0);
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	GiveLateParts(*this, Run.P());
	TestTrue(*Why, Run.M().TopUpAssembly(Why));
	TestTrue(*Why, Run.M().AbandonAssembly(nullptr, Why));
	TestEqual(TEXT("pistol"), Run.P().Quantity(N(Broken)), 1);
	TestEqual(TEXT("servo"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))), 1);
	TestEqual(TEXT("alloy"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 2);
	TestEqual(TEXT("nanites"), Run.P().Quantity(N(TEXT("nanite_residue"))), 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAWaitingJobSurvivesTheSave, "Ashfall.Crafting.AWaitingJobSurvivesTheSave", AshfallTests::Flags)
bool FAshfallCraftingAWaitingJobSurvivesTheSave::RunTest(const FString& Parameters)
{
	FBench Run;
	Give(*this, Run.P(), { { N(Broken), 1 } });
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	Run.M().AssemblyBlob = TEXT("{\"v\":2}");
	Run.M().AssemblyStageId = TEXT("s2");
	Run.M().AssemblyStageLabel = TEXT("Open the servo");
	FString Json;
	const FAshfallCraftingState Parsed = RoundTrip(*this, Run.M().Capture(), &Json);
	TestTrue(*Json, Json.Contains(TEXT("\"waiting\":[\"s2\"]")));
	FBench Copy;
	Copy.M().Restore(&Parsed);
	if (!TestNotNull(TEXT("ticket"), Copy.M().OpenTicket())) return false;
	TestEqual(TEXT("waiting"), Copy.M().OpenTicket()->Waiting, TArray<FString>({ TEXT("s2") }));
	TestEqual(TEXT("three"), Copy.M().AssemblyWaitingFor().Num(), 3);
	TestTrue(TEXT("pistol only"), SameMap(Inputs(*Copy.M().OpenTicket()), TMap<FName, int32>({ { N(Broken), 1 } })));
	TestEqualSensitive(TEXT("label"), Copy.M().AssemblyStageLabel, FString(TEXT("Open the servo")));
	GiveLateParts(*this, Copy.P());
	TestTrue(*Why, Copy.M().TopUpAssembly(Why));
	const FAshfallAssemblyResult Standard = Result(EAshfallCraftQuality::Standard);
	TestTrue(*Why, Copy.M().CompleteAssembly(&Standard, Why));
	FBench Older;
	const FAshfallCraftingState OldState = ParseState(*this, TEXT("{\"known\":[\"recipe_grip_stabilised_pistol\"],\"bench\":{\"recipeId\":\"recipe_grip_stabilised_pistol\",\"stationId\":\"station_field_fabricator\",\"weaponId\":\"weapon_scrap_pistol\",\"inputs\":[{\"itemId\":\"droid_servo_damaged\",\"quantity\":1}]}}"));
	Older.M().Restore(&OldState);
	TestNotNull(TEXT("older ticket"), Older.M().OpenTicket());
	TestEqual(TEXT("older waits for nothing"), Older.M().AssemblyWaitingFor().Num(), 0);
	FBench Odd;
	FAshfallCraftingState OddState;
	OddState.Known = { GripRecipe };
	FAshfallBenchTicketState Bench;
	Bench.RecipeId = GripRecipe;
	Bench.StationId = Station;
	Bench.WeaponId = Pistol;
	Bench.Waiting = { TEXT("s2"), TEXT("s9") };
	OddState.Bench = Bench;
	Odd.M().Restore(&OddState);
	TestEqual(TEXT("unknown stage dropped"), Odd.M().OpenTicket()->Waiting, TArray<FString>({ TEXT("s2") }));
	return true;
}

#if ASHFALL_CRAFTING_TESTS_HAVE_STASH
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingPinnedPartsTrackPackLocker, "Ashfall.Crafting.PinnedPartsTrackPackLockerAndOverlappingRequirements", AshfallTests::Flags)
bool FAshfallCraftingPinnedPartsTrackPackLocker::RunTest(const FString& Parameters)
{
	FAshfallItemSpec Coil = AshfallTests::Item(TEXT("coil"), TEXT("Coil"), 0, 0);
	Coil.Tags = { TEXT("metal") };
	FAshfallItemSpec Alloy = AshfallTests::Item(TEXT("alloy"), TEXT("Alloy"), 0, 0);
	Alloy.Tags = { TEXT("metal") };
	const TArray<FAshfallItemSpec> Items = { Coil, Alloy };
	TSharedRef<FAshfallCraftingCatalog> D = MakeShared<FAshfallCraftingCatalog>();
	D->Weapons.AddDefaulted_GetRef().Id = TEXT("weapon");
	FAshfallCraftRecipe& R = D->Recipes.AddDefaulted_GetRef();
	R.Id = TEXT("example");
	R.Name = TEXT("Test recipe");
	R.bKnownByDefault = true;
	R.Inputs = { { TEXT("tag"), TEXT("metal"), 1 }, { TEXT("item"), TEXT("coil"), 1 } };
	TUniquePtr<FAshfallShopModel> Pack = NewPack(Items);
	Give(*this, *Pack, { { N(TEXT("coil")), 1 }, { N(TEXT("alloy")), 1 } });
	FAshfallStashModel Stash;
	FString Why;
	TestTrue(*Why, Stash.Store(*Pack, N(TEXT("alloy")), 1, Why));
	bool bOpen = false;
	FAshfallCraftingModel Model(D, Items, *Pack, [] { return true; });
	Model.Reserve = &Stash;
	Model.ReserveOpen = [&bOpen] { return bOpen; };
	TestTrue(TEXT("pin"), Model.SetPinnedRecipe(TEXT("example")));
	TArray<FAshfallRecipePartProgress> Parts = Model.PartsFor(Model.PinnedRecipe());
	TestTrue(TEXT("closed locker"), Parts[0].Carried == 1 && Parts[0].Locker == 0 && Parts[0].Needed == 1);
	TestEqual(TEXT("coil covered"), Parts[1].Needed, 0);
	bOpen = true;
	Parts = Model.PartsFor(Model.PinnedRecipe());
	TestTrue(TEXT("open locker"), Parts[0].Carried == 1 && Parts[0].Locker == 1 && Parts[0].Needed == 0);
	TestEqual(TEXT("coil covered 2"), Parts[1].Needed, 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingReservationTakesTheLockerAfterThePack, "Ashfall.Crafting.ReservationTakesTheLockerAfterThePack", AshfallTests::Flags)
bool FAshfallCraftingReservationTakesTheLockerAfterThePack::RunTest(const FString& Parameters)
{
	FBench Run;
	FAshfallStashModel Stash;
	Run.M().Reserve = &Stash;
	Run.M().ReserveOpen = [] { return true; };
	Give(*this, Run.P(), { { N(Broken), 1 }, { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 1 }, { N(TEXT("nanite_residue")), 2 } });
	Give(*this, Run.P(), { { N(TEXT("scrap_alloy")), 1 } });
	FString R;
	TestTrue(*R, Stash.Store(Run.P(), N(TEXT("scrap_alloy")), 1, R));
	TestNotNull(*R, Run.M().BeginAssembly(GripRecipe, Station, R));
	TestEqual(TEXT("pack alloy"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("locker alloy"), Stash.Quantity(N(TEXT("scrap_alloy"))), 0);
	TestTrue(*R, Run.M().AbandonAssembly(nullptr, R));
	TestEqual(TEXT("back to the pack"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 2);
	Run.M().Reserve = nullptr;
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingTopUpTakesTheLockerAfterThePack, "Ashfall.Crafting.TopUpTakesTheLockerAfterThePack", AshfallTests::Flags)
bool FAshfallCraftingTopUpTakesTheLockerAfterThePack::RunTest(const FString& Parameters)
{
	FBench Run;
	FAshfallStashModel Stash;
	bool bOpen = false;
	Run.M().Reserve = &Stash;
	Run.M().ReserveOpen = [&bOpen] { return bOpen; };
	Give(*this, Run.P(), { { N(Broken), 1 } });
	FString Why;
	TestNotNull(*Why, Run.M().BeginAssembly(GripRecipe, Station, Why));
	Give(*this, Run.P(), { { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 1 }, { N(TEXT("nanite_residue")), 2 }, { N(TEXT("scrap_alloy")), 1 } });
	TestTrue(*Why, Stash.Store(Run.P(), N(TEXT("scrap_alloy")), 1, Why));
	TestFalse(TEXT("locker out of reach"), Run.M().TopUpAssembly(Why));
	TestEqual(TEXT("servo unmoved"), Run.P().Quantity(N(TEXT("droid_servo_damaged"))), 1);
	bOpen = true;
	TestTrue(*Why, Run.M().TopUpAssembly(Why));
	TestEqual(TEXT("pack alloy"), Run.P().Quantity(N(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("locker alloy"), Stash.Quantity(N(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("two on the bench"), Inputs(*Run.M().OpenTicket()).FindRef(N(TEXT("scrap_alloy"))), 2);
	Run.M().Reserve = nullptr;
	return true;
}
#endif

// ==== BenchStationTests. Not ported: WornQualityScalesArmourAndComesBack (ArmourTraining, character side),
// BrannsBenchRolesAreTheOldIds (AssemblyBench), GuidanceFollowsTheStation (FieldOrderSet). ====

namespace AshfallCraftingBenchTests
{
	/** BenchStationTests' Rig: the vest given a bench job on a copy, 500 credits, quality hooks, the vest's inputs granted. */
	struct FVestRig
	{
		TSharedRef<FAshfallCraftingCatalog> Catalog = Data();
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		TUniquePtr<FAshfallCraftingModel> Model;
		FVestRig(FAutomationTestBase& Test)
		{
			Catalog->FindRecipe(TEXT("recipe_field_vest"))->Assembly = TEXT("assembly_test_vest");
			Pack = NewPack(City().Items, 500);
			Character = MakeUnique<FAshfallCharacterModel>(Chars(), *Pack);
			Model = MakeUnique<FAshfallCraftingModel>(Catalog, City().Items, *Pack, [] { return false; }, FString(), Character.Get());
			Character->TakeQuality = [this](FName Id) { return Model->TakeForEquip(Id); };
			Character->ReturnQuality = [this](FName Id, EAshfallCraftQuality Q) { Model->ReturnFromEquip(Id, Q); };
			Model->Unlock(TEXT("recipe_field_vest"));
			for (const FAshfallCraftIngredient& I : Catalog->FindRecipe(TEXT("recipe_field_vest"))->Inputs)
			{
				FString M;
				Test.TestTrue(*M, Pack->Grant(I.ItemName(), I.Quantity, 0, M));
			}
		}
		~FVestRig()
		{
			Character->TakeQuality = nullptr;
			Character->ReturnQuality = nullptr;
			Model.Reset();
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAnItemJobNeedsNoWeapon, "Ashfall.Crafting.AnItemJobNeedsNoWeaponAndKeepsItsQuality", AshfallTests::Flags)
bool FAshfallCraftingAnItemJobNeedsNoWeapon::RunTest(const FString& Parameters)
{
	FVestRig Rig(*this);
	TestFalse(TEXT("not a weapon mod"), Rig.Model->MakesWeaponMod(TEXT("recipe_field_vest")));
	FString Reason;
	const FAshfallAssemblyTicket* Ticket = Rig.Model->BeginAssembly(TEXT("recipe_field_vest"), TEXT("station_armour_bench"), Reason);
	if (!TestNotNull(*Reason, Ticket)) return false;
	TestTrue(TEXT("no weapon"), Ticket->WeaponId.IsEmpty());
	FAshfallAssemblyResult Result;
	Result.RecipeId = TEXT("recipe_field_vest");
	Result.Quality = EAshfallCraftQuality::Fine;
	TestTrue(*Reason, Rig.Model->CompleteAssembly(&Result, Reason));
	TestEqual(TEXT("vest"), Rig.Pack->Quantity(N(TEXT("field_vest"))), 1);
	TestEqual(TEXT("fine"), int32(Rig.Model->BestCarried(N(TEXT("field_vest")))), int32(EAshfallCraftQuality::Fine));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAWeaponModJobStillNeedsItsWeapon, "Ashfall.Crafting.AWeaponModJobStillNeedsItsWeapon", AshfallTests::Flags)
bool FAshfallCraftingAWeaponModJobStillNeedsItsWeapon::RunTest(const FString& Parameters)
{
	FVestRig Rig(*this);
	TestTrue(TEXT("grip is a weapon mod"), Rig.Model->MakesWeaponMod(GripRecipe));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAnOldSaveReadsAsStandard, "Ashfall.Crafting.AnOldSaveReadsAsStandard", AshfallTests::Flags)
bool FAshfallCraftingAnOldSaveReadsAsStandard::RunTest(const FString& Parameters)
{
	FVestRig Rig(*this);
	FAshfallCharacterState State;
	State.Equipped = { { TEXT("armour_chest"), N(TEXT("field_vest")), FString() } };
	Rig.Character->Restore(&State);
	TestEqual(TEXT("standard"), int32(Rig.Character->EquippedQuality(TEXT("armour_chest"))), int32(EAshfallCraftQuality::Standard));
	return true;
}

// ==== BrannJobsTests. Not ported: everything about the AssemblyRecipe assets and the bench prefabs; the recipe half of
// EveryShortJobIsSoundData... and NoTimedCraftForAShortJobWhileItsBenchIsThere are ported. ====

namespace AshfallCraftingBenchTests
{
	static const TPair<const TCHAR*, const TCHAR*> ShortJobs[] = {
		{ TEXT("recipe_alloy_plate"), TEXT("station_field_fabricator") }, { TEXT("recipe_wound_coil"), TEXT("station_field_fabricator") },
		{ TEXT("recipe_charge_cell_core"), TEXT("station_field_fabricator") }, { TEXT("recipe_barrel_bored_alloy"), TEXT("station_fabrication_bench") },
		{ TEXT("recipe_cell_salvaged_capacitor"), TEXT("station_field_fabricator") }, { TEXT("recipe_field_helmet"), TEXT("station_armour_bench") } };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingEveryShortJobIsMadeByHand, "Ashfall.Crafting.EveryShortJobIsSoundDataAndItsRecipeIsMadeByHandAtBrannsBench", AshfallTests::Flags)
bool FAshfallCraftingEveryShortJobIsMadeByHand::RunTest(const FString& Parameters)
{
	for (const TPair<const TCHAR*, const TCHAR*>& Job : ShortJobs)
	{
		const FAshfallCraftRecipe* R = Shipped().FindRecipe(Job.Key);
		if (!TestNotNull(Job.Key, R)) continue;
		TestEqualSensitive(*(FString(Job.Key) + TEXT(".assembly")), R->Assembly, FString(TEXT("assembly_")) + FString(Job.Key).RightChop(7));
		TestEqualSensitive(*(FString(Job.Key) + TEXT(" station")), R->StationId, FString(Job.Value));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingNoTimedCraftForAShortJob, "Ashfall.Crafting.NoTimedCraftForAShortJobWhileItsBenchIsThere", AshfallTests::Flags)
bool FAshfallCraftingNoTimedCraftForAShortJob::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	Run.M().HandsOnAvailable = [](const FString&) { return true; };
	for (const TPair<const TCHAR*, const TCHAR*>& Job : ShortJobs)
	{
		TestTrue(Job.Key, Run.M().HasAssembly(Job.Key));
		TestTrue(Job.Key, Run.M().NeedsHandMade(Job.Key));
		FString Why;
		TestFalse(Job.Key, Run.M().TryCraft(Job.Key, Job.Value, Why));
	}
	Run.M().HandsOnAvailable = [](const FString&) { return false; };
	for (const TPair<const TCHAR*, const TCHAR*>& Job : ShortJobs) TestFalse(Job.Key, Run.M().NeedsHandMade(Job.Key));
	return true;
}

// ==== WardenKitTests. Not ported: ThePrimerIssuesNoKit (BermsTutorial component and the scene file); the FieldOrderSet half
// of EachKitSchematicIsRevealedByItsOwnOrder. ====

namespace AshfallCraftingBenchTests
{
	static const TCHAR* Kit[] = { TEXT("field_helmet"), TEXT("field_armguards"), TEXT("field_gloves"), TEXT("field_leggings") };
	static const TCHAR* KitOrders[] = { TEXT("order_kit_helmet"), TEXT("order_kit_arms"), TEXT("order_kit_hands"), TEXT("order_kit_legs") };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingKitPiecesAreBuiltNotBought, "Ashfall.Crafting.KitPiecesAreBuiltNotBought", AshfallTests::Flags)
bool FAshfallCraftingKitPiecesAreBuiltNotBought::RunTest(const FString& Parameters)
{
	const FAshfallNpcDefinition Mira = Npc(TEXT("npc_mira"));
	const FAshfallNpcDefinition Brann = Npc(TEXT("npc_brann"));
	for (const TCHAR* Id : Kit)
	{
		const FAshfallItemSpec& Item = *City().FindItem(N(Id));
		TestTrue(Id, Item.bExcludeFromTrade);
		TestFalse(*(FString(Id) + TEXT(" at Mira's")), FAshfallMerchantStock::CanBuy(Item, Mira.Shop));
		TestFalse(*(FString(Id) + TEXT(" at Brann's")), FAshfallMerchantStock::CanBuy(Item, Brann.Shop));
	}
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items, 500);
	FString R;
	TestFalse(TEXT("cannot buy"), Pack->Trade(N(TEXT("field_helmet")), true, R));
	TestEqual(TEXT("credits"), Pack->GetCredits(), 500);
	TestEqual(TEXT("none"), Pack->Quantity(N(TEXT("field_helmet"))), 0);
	for (const TCHAR* Id : { TEXT("field_vest"), TEXT("field_boots") }) TestTrue(Id, City().FindItem(N(Id))->bExcludeFromTrade);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingEachKitSchematicIsRevealed, "Ashfall.Crafting.EachKitSchematicIsRevealedByItsOwnOrder", AshfallTests::Flags)
bool FAshfallCraftingEachKitSchematicIsRevealed::RunTest(const FString& Parameters)
{
	FRun Run(Data(), false);
	TestEqualSensitive(TEXT("group name"), Shipped().GroupName(EAshfallRecipeGroup::Armour), FString(TEXT("Armour")));
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const FAshfallCraftRecipe* R = Shipped().Recipes.FindByPredicate([Index](const FAshfallCraftRecipe& X) { return X.OutputItemId == FName(Kit[Index]); });
		if (!TestNotNull(Kit[Index], R)) continue;
		TestEqual(*R->Id, int32(R->Group), int32(EAshfallRecipeGroup::Armour));
		TestFalse(*R->Id, R->bKnownByDefault);
		TestEqualSensitive(*R->Id, R->StationId, FString(R->Id == TEXT("recipe_field_helmet") ? TEXT("station_armour_bench") : TEXT("station_field_fabricator")));
		TestEqual(*R->Id, R->Requirements.Num(), 0);
		TestTrue(*R->Id, R->Unlocks.Num() == 1 && R->Unlocks[0].Type == TEXT("orderStart") && R->Unlocks[0].Id == KitOrders[Index]);
		TestFalse(*R->Id, Run.M().Knows(R->Id));
		TestTrue(*R->Id, Ids(Run.M().OrderStarted(KitOrders[Index])).Contains(R->Id));
	}
	TestTrue(TEXT("plate rolled from the first kit order"), Shipped().FindRecipe(TEXT("recipe_alloy_plate"))->Unlocks.ContainsByPredicate(
		[](const FAshfallCraftUnlock& U) { return U.Type == TEXT("orderStart") && U.Id == TEXT("order_kit_helmet"); }));
	TestTrue(TEXT("plate known"), Run.M().Knows(TEXT("recipe_alloy_plate")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingEveryKitMaterialDrops, "Ashfall.Crafting.EveryKitMaterialDropsFromSeveralBermsSources", AshfallTests::Flags)
bool FAshfallCraftingEveryKitMaterialDrops::RunTest(const FString& Parameters)
{
	const TArray<FAshfallLootTable>& Tables = Shipped().LootTables;
	for (const TCHAR* Id : { TEXT("strap_webbing"), TEXT("padded_liner"), TEXT("rivet_stock") })
	{
		const FAshfallItemSpec* Item = City().FindItem(N(Id));
		TestTrue(*(FString(Id) + TEXT(" is loot-only salvage")), Item->HasTag(TEXT("salvage")) && Item->bSellOnly && Item->PartsPrice == 0 && !FAshfallShopModel::SellsAsPart(Item));
		int32 Sources = 0;
		bool bProtected = true;
		for (const FAshfallLootTable& T : Tables)
		{
			bool bHere = false;
			for (const FAshfallLootEntry& E : T.Entries)
			{
				if (E.ItemId != N(Id)) continue;
				bHere |= E.Chance > 0;
				bProtected &= E.Chance >= 1 || E.PityAfter > 0;
			}
			Sources += bHere ? 1 : 0;
		}
		TestTrue(*(FString(Id) + TEXT(" from more than one source")), Sources >= 2);
		TestTrue(*(FString(Id) + TEXT(" has bad-luck protection")), bProtected);
	}
	const FAshfallLootTable* Drone = Shipped().FindLootTable(TEXT("loot_feral_scrap_drone"));
	TestFalse(TEXT("first contact drops no kit material"), Drone->Entries.ContainsByPredicate([](const FAshfallLootEntry& E)
	{
		return E.ItemId == FName(TEXT("strap_webbing")) || E.ItemId == FName(TEXT("padded_liner")) || E.ItemId == FName(TEXT("rivet_stock"));
	}));
	for (const FAshfallCraftRecipe& R : Shipped().Recipes)
	{
		if (R.Group != EAshfallRecipeGroup::Armour) continue;
		for (const FAshfallCraftIngredient& I : R.Inputs)
		{
			const bool bObtainable = Tables.ContainsByPredicate([&I](const FAshfallLootTable& T) { return T.Entries.ContainsByPredicate([&I](const FAshfallLootEntry& E) { return E.ItemId == I.ItemName(); }); })
				|| Shipped().Recipes.ContainsByPredicate([&I](const FAshfallCraftRecipe& X) { return X.OutputItemId == I.ItemName(); });
			TestTrue(*(R.Id + TEXT("/") + I.Id), bObtainable);
		}
	}
	return true;
}

// ==== ArmourEconomyTests. Not ported: AbsurdArmourStillLetsAQuarterThrough (PlayerCombat.ComputePhysicalDamage). ====

namespace AshfallCraftingBenchTests
{
	static const TCHAR* Built[] = { TEXT("field_vest"), TEXT("field_boots"), TEXT("field_helmet"), TEXT("field_armguards"), TEXT("field_gloves"), TEXT("field_leggings"),
		TEXT("warden_plate_carrier"), TEXT("armour_extra_plate"), TEXT("armour_impact_liner"), TEXT("armour_thermal_liner") };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingNoCounterSellsArmour, "Ashfall.Crafting.NoCounterSellsArmourOrACraftableUpgrade", AshfallTests::Flags)
bool FAshfallCraftingNoCounterSellsArmour::RunTest(const FString& Parameters)
{
	for (const TCHAR* NpcId : { TEXT("npc_mira"), TEXT("npc_brann"), TEXT("npc_tamsin") })
	{
		const FAshfallNpcDefinition Def = Npc(NpcId);
		for (const TCHAR* Id : Built) TestFalse(*(FString(NpcId) + TEXT(" sells ") + Id), FAshfallMerchantStock::CanBuy(*City().FindItem(N(Id)), Def.Shop));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingEveryPieceCanBeBuilt, "Ashfall.Crafting.EveryPieceTakenOffTheShelfCanBeBuilt", AshfallTests::Flags)
bool FAshfallCraftingEveryPieceCanBeBuilt::RunTest(const FString& Parameters)
{
	for (const TCHAR* Id : Built)
	{
		const FAshfallCraftRecipe* R = Shipped().Recipes.FindByPredicate([Id](const FAshfallCraftRecipe& X) { return X.OutputItemId == FName(Id) && !X.Id.EndsWith(TEXT("_service")); });
		TestTrue(Id, R && R->Unlocks.Num() > 0);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingUpgradesCostMoreThanAnEarlyPurse, "Ashfall.Crafting.UpgradesWithoutASchematicCostMoreThanAnEarlyPurse", AshfallTests::Flags)
bool FAshfallCraftingUpgradesCostMoreThanAnEarlyPurse::RunTest(const FString& Parameters)
{
	const int32 Purse = City().StartingCredits + 15;
	for (const TCHAR* Id : { TEXT("armour_leg_motor"), TEXT("armour_ankle_stabiliser"), TEXT("armour_grip_damper") })
	{
		const FAshfallItemSpec* Item = City().FindItem(N(Id));
		TestTrue(Id, Item && Item->BuyPrice >= Purse * 2);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingSavedCatalogKeepsTheDamageFloor, "Ashfall.Crafting.SavedCatalogKeepsTheDamageFloor", AshfallTests::Flags)
bool FAshfallCraftingSavedCatalogKeepsTheDamageFloor::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("armour floor"), Chars().ArmourMinFraction, .25f, 1e-4f);
	return true;
}

// ==== BermsProgressionDataTests. Not ported: the CityCatalog.Consumable("field_bandage") assertion of
// AllProgressionItemsAndConsumablesExist (consumables are not in FAshfallCityCatalog yet; the item rows are checked). ====

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAllProgressionItemsExist, "Ashfall.Crafting.AllProgressionItemsAndConsumablesExist", AshfallTests::Flags)
bool FAshfallCraftingAllProgressionItemsExist::RunTest(const FString& Parameters)
{
	for (const TCHAR* Id : { TEXT("salvaged_chest_plate"), TEXT("chest_rig_harness"), TEXT("ceramic_ballistic_plate"), TEXT("nanoweave_backing"), TEXT("rig_harness_frame"),
		TEXT("tread_strut"), TEXT("reinforced_sole"), TEXT("armoured_shell_casing"), TEXT("optic_visor_lens"), TEXT("berms_relay_key"), TEXT("med_dressing"), TEXT("med_biogel"),
		TEXT("med_nanosuture"), TEXT("field_bandage"), TEXT("propellant_tin"), TEXT("hardened_slug_core"), TEXT("capacitor_filament"), TEXT("ammo_rifle_standard"),
		TEXT("ammo_rifle_ap"), TEXT("ammo_rifle_emp"), TEXT("nano_dormant_matrix"), TEXT("nano_resonator_shard"), TEXT("nano_targeting_core") })
	{
		TestNotNull(*(FString(TEXT("Missing CityCatalog item: ")) + Id), City().FindItem(N(Id)));
	}
	const FAshfallItemSpec* Key = City().FindItem(N(TEXT("berms_relay_key")));
	if (Key)
	{
		TestTrue(TEXT("key tag"), Key->HasTag(TEXT("key")));
		TestTrue(TEXT("key not traded"), Key->bExcludeFromTrade);
		TestEqual(TEXT("key stack"), Key->MaxStack, 1);
	}
	for (const TCHAR* Id : { TEXT("nano_dormant_matrix"), TEXT("nano_resonator_shard"), TEXT("nano_targeting_core") })
	{
		const FAshfallItemSpec* Item = City().FindItem(N(Id));
		TestTrue(Id, Item && Item->HasTag(TEXT("nano_tech")) && Item->Rarity == EAshfallItemRarity::Rare && Item->SellPrice >= 40);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingAllProgressionRecipesCraftCleanly, "Ashfall.Crafting.AllProgressionRecipesExistAndCraftCleanly", AshfallTests::Flags)
bool FAshfallCraftingAllProgressionRecipesCraftCleanly::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	for (const TCHAR* Id : { TEXT("recipe_field_vest"), TEXT("recipe_warden_plate_carrier"), TEXT("recipe_field_boots"), TEXT("recipe_field_helmet"), TEXT("recipe_field_bandage"),
		TEXT("recipe_medkit"), TEXT("recipe_trauma_kit"), TEXT("recipe_ammo_rifle_standard"), TEXT("recipe_ammo_rifle_ap"), TEXT("recipe_ammo_rifle_emp") })
	{
		TestNotNull(*(FString(TEXT("Missing recipe: ")) + Id), D.FindRecipe(Id));
	}
	auto Qty = [](const FAshfallCraftRecipe& R, const TCHAR* Id)
	{
		const FAshfallCraftIngredient* I = R.Inputs.FindByPredicate([Id](const FAshfallCraftIngredient& X) { return X.Id == Id; });
		return I ? I->Quantity : -1;
	};
	const FAshfallCraftRecipe& Vest = *D.FindRecipe(TEXT("recipe_field_vest"));
	TestEqual(TEXT("vest output"), Vest.OutputItemId, N(TEXT("field_vest")));
	TestEqual(TEXT("plates"), Qty(Vest, TEXT("salvaged_chest_plate")), 3);
	TestEqual(TEXT("harness"), Qty(Vest, TEXT("chest_rig_harness")), 2);
	TestEqual(TEXT("alloy plates"), Qty(Vest, TEXT("alloy_plate")), 2);
	const FAshfallCraftRecipe& Carrier = *D.FindRecipe(TEXT("recipe_warden_plate_carrier"));
	TestEqual(TEXT("carrier output"), Carrier.OutputItemId, N(TEXT("warden_plate_carrier")));
	TestEqual(TEXT("ceramic"), Qty(Carrier, TEXT("ceramic_ballistic_plate")), 3);
	TestEqual(TEXT("nanoweave"), Qty(Carrier, TEXT("nanoweave_backing")), 2);
	TestEqual(TEXT("frame"), Qty(Carrier, TEXT("rig_harness_frame")), 1);
	const FAshfallCraftRecipe& Boots = *D.FindRecipe(TEXT("recipe_field_boots"));
	TestTrue(TEXT("boots parts"), Qty(Boots, TEXT("tread_strut")) > 0 && Qty(Boots, TEXT("reinforced_sole")) > 0);
	TArray<FString> Helmet;
	for (const FAshfallCraftIngredient& I : D.FindRecipe(TEXT("recipe_field_helmet"))->Inputs) Helmet.Add(I.Id);
	TestTrue(TEXT("helmet inputs"), SameSet(Helmet, { TEXT("alloy_plate"), TEXT("padded_liner"), TEXT("strap_webbing"), TEXT("rivet_stock") }));
	for (const TCHAR* Part : { TEXT("armoured_shell_casing"), TEXT("optic_visor_lens") })
	{
		TestTrue(Part, D.LootTables.ContainsByPredicate([Part](const FAshfallLootTable& T) { return T.Entries.ContainsByPredicate([Part](const FAshfallLootEntry& E) { return E.ItemId == FName(Part); }); }));
	}
	FRun Run;
	TestTrue(TEXT("vest shown"), Ids(Run.M().OrderStarted(TEXT("order_nothing_off_the_shelf"))).Contains(TEXT("recipe_field_vest")));
	Give(*this, Run.P(), { { N(TEXT("salvaged_chest_plate")), 3 }, { N(TEXT("chest_rig_harness")), 2 }, { N(TEXT("alloy_plate")), 2 }, { N(TEXT("strap_webbing")), 4 }, { N(TEXT("rivet_stock")), 4 } });
	FString Err;
	TestTrue(*Err, Run.M().TryCraft(TEXT("recipe_field_vest"), TEXT("station_armour_bench"), Err));
	TestEqual(TEXT("vest"), Run.P().Quantity(N(TEXT("field_vest"))), 1);
	TestTrue(TEXT("bandage shown"), Ids(Run.M().Acquire(N(TEXT("med_dressing")))).Contains(TEXT("recipe_field_bandage")));
	TestTrue(TEXT("ammo shown"), Ids(Run.M().Acquire(N(TEXT("propellant_tin")))).Contains(TEXT("recipe_ammo_rifle_standard")));
	Give(*this, Run.P(), { { N(TEXT("med_dressing")), 2 }, { N(TEXT("scrap_alloy")), 1 }, { N(TEXT("propellant_tin")), 1 } });
	TestTrue(*Err, Run.M().TryCraft(TEXT("recipe_field_bandage"), Station, Err));
	TestEqual(TEXT("bandage"), Run.P().Quantity(N(TEXT("field_bandage"))), 1);
	TestTrue(*Err, Run.M().TryCraft(TEXT("recipe_ammo_rifle_standard"), Station, Err));
	TestEqual(TEXT("ammo"), Run.P().Quantity(N(TEXT("ammo_rifle_standard"))), 12);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingRelayKeyIsGuaranteed, "Ashfall.Crafting.RelayKeyIsGuaranteedUntilCollectedOnForemanAndStrongbox", AshfallTests::Flags)
bool FAshfallCraftingRelayKeyIsGuaranteed::RunTest(const FString& Parameters)
{
	const FName KeyId = N(TEXT("berms_relay_key"));
	for (const TCHAR* TableId : { TEXT("loot_depot_foreman"), TEXT("loot_caravan_strongbox") })
	{
		const FAshfallLootTable& T = *Shipped().FindLootTable(TableId);
		const TArray<FAshfallLootEntry> Entries = T.Entries.FilterByPredicate([KeyId](const FAshfallLootEntry& E) { return E.ItemId == KeyId; });
		if (!TestEqual(*(FString(TableId) + TEXT(" key entry")), Entries.Num(), 1)) continue;
		TestTrue(*(FString(TableId) + TEXT(" guarantees the key")), Entries[0].bGuaranteeUntilCollected);
		FAshfallLootBook Book(20261122);
		TestTrue(*(FString(TableId) + TEXT(" first roll")), Book.Roll(T).ContainsByPredicate([KeyId](const FAshfallItemStack& S) { return S.ItemId == KeyId && S.Quantity == 1; }));
		Book.MarkCollected(KeyId);
		bool bAgain = false;
		for (int32 Index = 0; Index < 20; ++Index) bAgain |= Book.Roll(T).ContainsByPredicate([KeyId](const FAshfallItemStack& S) { return S.ItemId == KeyId; });
		TestFalse(*(FString(TableId) + TEXT(" never again")), bAgain);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingDormantNanoSeedsDrop, "Ashfall.Crafting.DormantNanoSeedsDropOnBandThreeTables", AshfallTests::Flags)
bool FAshfallCraftingDormantNanoSeedsDrop::RunTest(const FString& Parameters)
{
	auto Drops = [](const TCHAR* TableId, const TCHAR* Id)
	{
		return Shipped().FindLootTable(TableId)->Entries.ContainsByPredicate([Id](const FAshfallLootEntry& E) { return E.ItemId == FName(Id) && E.Chance > 0 && E.PityAfter > 0; });
	};
	TestTrue(TEXT("sentinel"), Drops(TEXT("loot_post_sentinel"), TEXT("nano_dormant_matrix")));
	TestTrue(TEXT("reaper"), Drops(TEXT("loot_scrap_reaper"), TEXT("nano_resonator_shard")));
	for (const TCHAR* Id : { TEXT("nano_dormant_matrix"), TEXT("nano_resonator_shard"), TEXT("nano_targeting_core") }) TestTrue(Id, Drops(TEXT("loot_nextlevel_strongbox"), Id));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingFieldVestPartsAverageThreeToFiveRuns, "Ashfall.Crafting.FieldVestPartsAverageThreeToFiveRunsWithPityCap", AshfallTests::Flags)
bool FAshfallCraftingFieldVestPartsAverageThreeToFiveRuns::RunTest(const FString& Parameters)
{
	const FAshfallCraftingCatalog& D = Shipped();
	const FAshfallLootTable& Worker = *D.FindLootTable(TEXT("loot_feral_worker_droid"));
	const FAshfallLootTable& Heap = *D.FindLootTable(TEXT("loot_scrap_heap"));
	const FAshfallLootTable& Outer = *D.FindLootTable(TEXT("loot_berms_outer"));
	const FAshfallLootTable& Wreck = *D.FindLootTable(TEXT("loot_wreck_carcass"));
	const FAshfallLootTable& DroneWreck = *D.FindLootTable(TEXT("loot_drone_wreck"));
	const FName Plate = N(TEXT("salvaged_chest_plate")), Harness = N(TEXT("chest_rig_harness"));
	TestEqual(TEXT("plate pity"), Worker.Entries.FindByPredicate([Plate](const FAshfallLootEntry& E) { return E.ItemId == Plate; })->PityAfter, 4);
	TestEqual(TEXT("harness pity"), Wreck.Entries.FindByPredicate([Harness](const FAshfallLootEntry& E) { return E.ItemId == Harness; })->PityAfter, 4);
	const int32 Trials = 200;
	int32 TotalRuns = 0, MaxRuns = 0;
	for (int32 T = 0; T < Trials; ++T)
	{
		FAshfallLootBook Book(uint64(1000 + T * 37));
		int32 Plates = 0, Harnesses = 0, Runs = 0;
		while ((Plates < 3 || Harnesses < 2) && Runs < 30)
		{
			Runs++;
			for (const FAshfallLootTable* Source : { &Worker, &Worker, &Heap, &Outer, &Wreck, &DroneWreck })
			{
				for (const FAshfallItemStack& Drop : Book.Roll(Source))
				{
					if (Drop.ItemId == Plate) Plates += Drop.Quantity;
					else if (Drop.ItemId == Harness) Harnesses += Drop.Quantity;
				}
			}
		}
		TotalRuns += Runs;
		MaxRuns = FMath::Max(MaxRuns, Runs);
	}
	const double Average = double(TotalRuns) / Trials;
	TestTrue(*FString::Printf(TEXT("Expected 3-5 runs average for field_vest, got %.2f (max %d)"), Average, MaxRuns), Average >= 3.0 && Average <= 5.0);
	TestTrue(*FString::Printf(TEXT("Pity cap should prevent extreme bad luck; got max %d runs"), MaxRuns), MaxRuns <= 6);
	return true;
}

// ==== CraftDevCommands (no Unity test; the dev.craft.* mapping the session wires to the QA mailbox) ====

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCraftingDevCommandsMapToTheModel, "Ashfall.Crafting.DevCommandsMapToTheModel", AshfallTests::Flags)
bool FAshfallCraftingDevCommandsMapToTheModel::RunTest(const FString& Parameters)
{
	FBench Run;
	FString Code, Error, Notice;
	bool bCool = false;
	TestTrue(TEXT("handles"), FAshfallCraftDevCommands::Handles(TEXT("dev.craft.fit")));
	TestTrue(*Error, FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.fit"), { { TEXT("itemId"), GripItem }, { TEXT("quality"), TEXT("Fine") } }, Code, Error, Notice, bCool));
	TestEqualSensitive(TEXT("notice"), Notice, FString(TEXT("Stabilised Pistol Grip \u00B7 Fine fitted.")));
	TestEqual(TEXT("fine grip"), int32(Run.M().Loadout().Quality(TEXT("grip"))), int32(EAshfallCraftQuality::Fine));
	TestEqual(TEXT("grip not in the pack"), Run.P().Quantity(N(GripItem)), 0);
	TestFalse(TEXT("bad quality"), FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.fit"), { { TEXT("itemId"), GripItem }, { TEXT("quality"), TEXT("fine") } }, Code, Error, Notice, bCool));
	TestEqualSensitive(TEXT("invalid_argument"), Code, FString(TEXT("invalid_argument")));
	TestTrue(*Error, FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.strip"), { { TEXT("slot"), TEXT("grip") } }, Code, Error, Notice, bCool));
	TestTrue(TEXT("stripped"), Run.M().Loadout().Fitted(TEXT("grip")).IsNone());
	TestTrue(*Error, FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.handmade"), { { TEXT("recipeId"), GripRecipe } }, Code, Error, Notice, bCool));
	TestTrue(TEXT("hand made"), Run.M().HandMade(GripRecipe));
	TestFalse(TEXT("no job"), FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.handmade"), { { TEXT("recipeId"), TEXT("recipe_medkit") } }, Code, Error, Notice, bCool));
	TestEqualSensitive(TEXT("unknown_recipe"), Code, FString(TEXT("unknown_recipe")));
	TestFalse(TEXT("weapon"), FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.strip"), { { TEXT("slot"), TEXT("grip") }, { TEXT("weaponId"), TEXT("weapon_none") } }, Code, Error, Notice, bCool));
	TestEqualSensitive(TEXT("unknown_weapon"), Code, FString(TEXT("unknown_weapon")));
	TestTrue(TEXT("heat"), FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.heat"), {}, Code, Error, Notice, bCool) && bCool);
	TestFalse(TEXT("unknown"), FAshfallCraftDevCommands::Execute(Run.M(), TEXT("dev.craft.nope"), {}, Code, Error, Notice, bCool));
	TestEqualSensitive(TEXT("unknown_action"), Code, FString(TEXT("unknown_action")));
	return true;
}

#endif
