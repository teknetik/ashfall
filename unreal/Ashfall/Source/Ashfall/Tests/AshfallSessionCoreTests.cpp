// Survival (Unity SurvivalTests), radio queue (GameplayV2FixesTests / GameplayV2Batch2Tests) and home locker
// (HomeJournalHotbarTests) model tests.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallRadioQueue.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallStashModel.h"
#include "Game/AshfallSurvivalModel.h"

namespace AshfallCoreTests
{
	static FAshfallSurvivalRules Rules()
	{
		FAshfallSurvivalRules R;
		R.StartFood = 80; R.StartWater = 80; R.FoodMinutesToEmpty = 100; R.WaterMinutesToEmpty = 50; R.RunFoodScale = 1.5f;
		R.RunWaterScale = 2; R.OutsideWaterScale = 1.5f; R.FoodPerSleptHour = 1; R.WaterPerSleptHour = 2;
		return R;
	}

	static FAshfallSurvivalState State(float Food, float Water)
	{
		FAshfallSurvivalState S;
		S.Food = Food; S.Water = Water; S.bSaved = true;
		return S;
	}

	static bool City(FAutomationTestBase& Test, FAshfallCityCatalog& Out)
	{
		FString Error;
		const bool bOk = FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), Out, Error);
		Test.TestTrue(*FString::Printf(TEXT("city catalog loads (%s)"), *Error), bOk);
		return bOk;
	}

	static const TCHAR* Provisions[] = { TEXT("water_flask"), TEXT("clay_water_jug"), TEXT("date_well_dates"), TEXT("karaveen_flatbread"), TEXT("trail_ration") };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSurvivalMetersDrain, "Ashfall.Survival.MetersDrainWithPlaySprintOutsideAndSleep", AshfallTests::Flags)
bool FAshfallSurvivalMetersDrain::RunTest(const FString& Parameters)
{
	FAshfallSurvivalModel M(AshfallCoreTests::Rules());
	TestEqual(TEXT("food"), M.Food(), 80.f);
	TestEqual(TEXT("water"), M.Water(), 80.f);
	M.Tick(60, false, false);
	TestEqual(TEXT("food 1 min"), M.Food(), 79.f, 1e-3f);
	TestEqual(TEXT("water 1 min"), M.Water(), 78.f, 1e-3f);
	M.Tick(60, true, true);
	TestEqual(TEXT("food sprint"), M.Food(), 77.5f, 1e-3f);
	TestEqual(TEXT("sprint x2 and outside x1.5"), M.Water(), 72.f, 1e-3f);
	M.Sleep(8);
	TestEqual(TEXT("food sleep"), M.Food(), 69.5f, 1e-3f);
	TestEqual(TEXT("water sleep"), M.Water(), 56.f, 1e-3f);
	M.Tick(-5, false, false);
	M.Tick(NAN, false, false);
	TestEqual(TEXT("no drain from bad time steps"), M.Water(), 56.f, 1e-3f);
	M.Tick(3600 * 10, true, true);
	TestEqual(TEXT("food clamped"), M.Food(), 0.f);
	TestEqual(TEXT("water clamped at empty"), M.Water(), 0.f);
	FAshfallSurvivalRules OffRules;
	OffRules.bEnabled = false; OffRules.StartFood = 50; OffRules.StartWater = 50;
	FAshfallSurvivalModel Off(OffRules);
	Off.Tick(600, true, true);
	Off.Sleep(10);
	TestEqual(TEXT("off food"), Off.Food(), 50.f);
	TestEqual(TEXT("off water"), Off.Water(), 50.f);
	TestEqual(TEXT("off regen"), Off.RegenScale(), 1.f);
	TestEqual(TEXT("off loss"), Off.HealthLossPerSecond(), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSurvivalLowAndEmpty, "Ashfall.Survival.LowAndEmptyMetersSlowRegenWearHealthAndStopSprinting", AshfallTests::Flags)
bool FAshfallSurvivalLowAndEmpty::RunTest(const FString& Parameters)
{
	using namespace AshfallCoreTests;
	const FAshfallSurvivalRules R = Rules();
	FAshfallSurvivalModel M(R);
	TestEqual(TEXT("regen"), M.RegenScale(), 1.f);
	TestEqual(TEXT("loss"), M.HealthLossPerSecond(), 0.f);
	TestFalse(TEXT("sprint"), M.SprintBlocked());
	FAshfallSurvivalState S = State(20, 80);
	M.Restore(&S);
	TestTrue(TEXT("food low"), M.FoodLevel() == EAshfallSurvivalLevel::Low);
	TestEqual(TEXT("low regen"), M.RegenScale(), R.LowRegenScale);
	TestEqual(TEXT("low loss"), M.HealthLossPerSecond(), 0.f);
	S = State(0, 80);
	M.Restore(&S);
	TestEqual(TEXT("empty regen"), M.RegenScale(), 0.f);
	TestEqual(TEXT("starving"), M.HealthLossPerSecond(), R.StarvingHealthPerSecond);
	TestFalse(TEXT("hunger does not stop sprinting"), M.SprintBlocked());
	S = State(0, 0);
	M.Restore(&S);
	TestEqual(TEXT("both"), M.HealthLossPerSecond(), R.StarvingHealthPerSecond + R.DehydratedHealthPerSecond);
	TestTrue(TEXT("sprint blocked"), M.SprintBlocked());
	TestEqualSensitive(TEXT("parched"), FAshfallSurvivalModel::Word(M.WaterLevel(), true), FString(TEXT("Parched")));
	TestEqualSensitive(TEXT("hungry"), FAshfallSurvivalModel::Word(EAshfallSurvivalLevel::Low, false), FString(TEXT("Hungry")));
	M.Revive();
	TestEqual(TEXT("revive food"), M.Food(), R.DownedMinimum);
	TestEqual(TEXT("revive water"), M.Water(), R.DownedMinimum);
	TestEqual(TEXT("drink"), M.Drink(200), 100 - R.DownedMinimum, 1e-3f);
	TestTrue(TEXT("full"), M.WaterFull());
	TestEqual(TEXT("drink when full"), M.Drink(10), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSurvivalSavedRoundTrip, "Ashfall.Survival.SavedMetersRoundTripAndOlderSavesStartFresh", AshfallTests::Flags)
bool FAshfallSurvivalSavedRoundTrip::RunTest(const FString& Parameters)
{
	using namespace AshfallCoreTests;
	FAshfallSurvivalModel M(Rules());
	FAshfallSurvivalState S = State(12.5f, 40);
	M.Restore(&S);
	const FAshfallSurvivalState Read = FAshfallSurvivalState::FromJson(M.Capture().ToJson());
	FAshfallSurvivalModel Back(Rules());
	Back.Restore(&Read);
	TestEqual(TEXT("food"), Back.Food(), 12.5f);
	TestEqual(TEXT("water"), Back.Water(), 40.f);
	const FAshfallSurvivalState Old = FAshfallSurvivalState::FromJson(nullptr);
	TestFalse(TEXT("an older save carries no survival record"), Old.bSaved);
	Back.Restore(&Old);
	TestEqual(TEXT("no survival field: start food"), Back.Food(), 80.f);
	TestEqual(TEXT("no survival field: start water"), Back.Water(), 80.f);
	S = State(NAN, INFINITY);
	Back.Restore(&S);
	TestEqual(TEXT("nan"), Back.Food(), 80.f);
	TestEqual(TEXT("inf"), Back.Water(), 80.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSurvivalNadjeSells, "Ashfall.Survival.NadjeSellsTheProvisionsAndMiraKeepsOnlyTheFlask", AshfallTests::Flags)
bool FAshfallSurvivalNadjeSells::RunTest(const FString& Parameters)
{
	using namespace AshfallCoreTests;
	FAshfallCityCatalog Catalog;
	if (!City(*this, Catalog)) return false;
	FAshfallShopModel Pack;
	Pack.Initialize(Catalog.Items, 0);
	TestTrue(TEXT("survival enabled"), Catalog.Survival.bEnabled);
	FAshfallCharacterCatalog Characters;
	FString Error;
	TestTrue(TEXT("character catalog"), FAshfallCharacterCatalog::LoadFile(AshfallTests::PortData(TEXT("character_catalog.json")), Characters, Error));
	TSet<FName> Expected;
	for (const TCHAR* Id : Provisions)
	{
		const FAshfallItemSpec* Item = Catalog.FindItem(Id);
		const FAshfallConsumableSpec* Use = Catalog.Consumable(Id);
		if (!TestNotNull(Id, Item) || !TestNotNull(Id, Use)) continue;
		Expected.Add(Id);
		TestTrue(Id, Item->HasTag(TEXT("provisions")) && Item->BuyPrice > 0 && Item->SellPrice > 0 && Item->WeightKg > 0);
		TestTrue(Id, Use->RestoreFood + Use->RestoreWater > 0);
		TestEqual(Id, Use->RestoreHealth + Use->RestoreNano + Use->OverclockSeconds, 0.f);
		TestFalse(*FString::Printf(TEXT("%s needs no pouch"), Id), FAshfallCarryMounts::NeedsMount(&Characters, Id));
	}
	TestTrue(TEXT("the city loop's flask can be drunk"), Catalog.Consumable(TEXT("water_flask")) && Catalog.Consumable(TEXT("water_flask"))->RestoreWater > 0);
	FAshfallNpcDefinition Nadje, Mira, Tamsin;
	TestTrue(TEXT("nadje"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_nadje.json")), Nadje, Error));
	TestTrue(TEXT("mira"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_mira.json")), Mira, Error));
	TestTrue(TEXT("tamsin"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_tamsin.json")), Tamsin, Error));
	TestTrue(TEXT("nadje's counter"), Nadje.Shop.bSupplies && !Nadje.Shop.bParts && !Nadje.Shop.bSalvage && !Nadje.Shop.bMagazines);
	TSet<FName> NadjeSells;
	for (const FAshfallItemSpec* I : FAshfallMerchantStock::Items(Pack, Nadje.Shop, false)) NadjeSells.Add(I->Id);
	TestTrue(TEXT("Nadje sells exactly the provisions"), NadjeSells.Num() == Expected.Num() && NadjeSells.Includes(Expected));
	TSet<FName> MiraSells, TamsinSells;
	for (const FAshfallItemSpec* I : FAshfallMerchantStock::Items(Pack, Mira.Shop, false)) MiraSells.Add(I->Id);
	for (const FAshfallItemSpec* I : FAshfallMerchantStock::Items(Pack, Tamsin.Shop, false)) TamsinSells.Add(I->Id);
	TestTrue(TEXT("Mira sells the flask"), MiraSells.Contains(TEXT("water_flask")));
	for (int32 I = 1; I < UE_ARRAY_COUNT(Provisions); ++I)
	{
		TestFalse(TEXT("caravan food and jugs are Nadje's"), MiraSells.Contains(Provisions[I]));
	}
	for (const TCHAR* Id : Provisions) TestFalse(TEXT("Tamsin sells no provisions"), TamsinSells.Contains(Id));
	for (const TCHAR* NodeId : { TEXT("greeting"), TEXT("routes"), TEXT("letter_wait") })
	{
		const FAshfallDialogueNode* Node = Nadje.FindNode(NodeId);
		if (!TestNotNull(NodeId, Node)) continue;
		int32 Shops = 0;
		for (const FAshfallDialogueChoice& C : Node->Choices) Shops += C.Action == TEXT("shop") ? 1 : 0;
		TestEqual(NodeId, Shops, 1);
		TestTrue(NodeId, Node->Choices.Num() <= 4);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRadioQueueTiming, "Ashfall.Radio.RadioLinesStayLongEnoughQueueAndPauseOutsidePlay", AshfallTests::Flags)
bool FAshfallRadioQueueTiming::RunTest(const FString& Parameters)
{
	FAshfallRadioQueue Radio;
	TArray<FString> Words;
	Words.Init(TEXT("word"), 58);
	const FString Briefing = FString::Join(Words, TEXT(" "));
	TestTrue(TEXT("a 58-word briefing is readable"), Radio.Timing.For(Briefing) >= 18.f);
	TestEqual(TEXT("short line"), Radio.Timing.For(TEXT("Short line.")), Radio.Timing.MinSeconds);
	TestTrue(TEXT("say"), Radio.Say(Briefing, TEXT("Warden Ossa")));
	TestFalse(TEXT("next waits"), Radio.Say(TEXT("Next order."), TEXT("Warden Ossa"), 1));
	TestFalse(TEXT("duplicates are ignored"), Radio.Say(Briefing, TEXT("Warden Ossa")));
	TestEqual(TEXT("pending"), Radio.Pending(), 1);
	TestFalse(TEXT("no tick outside play"), Radio.Tick(100, false));
	TestEqualSensitive(TEXT("the clock stops outside play"), Radio.Text(), Briefing);
	TestFalse(TEXT("still showing"), Radio.Tick(Radio.Timing.For(Briefing) - .5f, true));
	TestEqualSensitive(TEXT("briefing"), Radio.Text(), Briefing);
	TestTrue(TEXT("ends"), Radio.Tick(1, true));
	TestFalse(TEXT("a short gap before the next line"), Radio.Showing());
	TestTrue(TEXT("gap over"), Radio.Tick(1.1f, true));
	TestEqualSensitive(TEXT("next"), Radio.Text(), FString(TEXT("Next order.")));
	TestTrue(TEXT("cleared"), Radio.Tick(Radio.Timing.MaxSeconds, true));
	TestFalse(TEXT("not showing"), Radio.Showing());
	TestTrue(TEXT("no text"), Radio.Text().IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRadioQueueStale, "Ashfall.Radio.StaleLinesDropAndUrgentLinesJumpTheQueue", AshfallTests::Flags)
bool FAshfallRadioQueueStale::RunTest(const FString& Parameters)
{
	using Q = FAshfallRadioQueue;
	int32 Index = 2;
	Q Radio;
	Radio.IsStale = [&Index](const FString& Tag) { return Q::IsOrderTagStale(Tag, Index); };
	TestTrue(TEXT("first shows"), Radio.Say(TEXT("Order two done."), TEXT("Ossa"), 0, Q::RadioTag(1, TEXT("done"))));
	Radio.Say(TEXT("Order three briefing."), TEXT("Ossa"), 4.5f, Q::RadioTag(2, TEXT("brief")));
	Index = 3;
	Radio.Say(TEXT("Order three done."), TEXT("Ossa"), 0, Q::RadioTag(2, TEXT("done")));
	Radio.Say(TEXT("Order four briefing."), TEXT("Ossa"), 4.5f, Q::RadioTag(3, TEXT("brief")));
	TestEqual(TEXT("the order-three briefing is stale"), Radio.Drop(), 1);
	const TArray<FString> Tags = Radio.PendingTags();
	TestTrue(TEXT("pending tags"), Tags.Num() == 2 && Tags[0] == TEXT("order:2:done") && Tags[1] == TEXT("order:3:brief"));
	TestEqualSensitive(TEXT("the line on screen finishes"), Radio.Text(), FString(TEXT("Order two done.")));
	Radio.Tick(1, true);
	TestTrue(TEXT("urgent shows"), Radio.Say(TEXT("Optics flaring: step back!"), TEXT("Ossa"), 0, Q::RadioTag(3, TEXT("engage")), true));
	TestEqualSensitive(TEXT("urgent"), Radio.Text(), FString(TEXT("Optics flaring: step back!")));
	TestEqualSensitive(TEXT("interrupted resumes"), Radio.PendingTags()[0], FString(TEXT("order:1:done")));
	Radio.Tick(Radio.Timing.MaxSeconds, true);
	TestEqualSensitive(TEXT("superseded skipped"), Radio.Text(), FString(TEXT("Order three done.")));
	Index = 4;
	Radio.Tick(Radio.Timing.MaxSeconds, true);
	TestFalse(TEXT("order four's briefing went stale"), Radio.Showing());
	TestEqual(TEXT("none pending"), Radio.Pending(), 0);
	TestTrue(TEXT("3 brief stale"), Q::IsOrderTagStale(TEXT("order:3:brief"), 4));
	TestFalse(TEXT("3 done fresh"), Q::IsOrderTagStale(TEXT("order:3:done"), 4));
	TestTrue(TEXT("2 done stale"), Q::IsOrderTagStale(TEXT("order:2:done"), 4));
	TestFalse(TEXT("primer"), Q::IsOrderTagStale(TEXT("primer"), 4));
	TestFalse(TEXT("null"), Q::IsOrderTagStale(FString(), 4));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRadioQueueVoiceSerialization, "Ashfall.Radio.VoicesSerializeByClipDuration", AshfallTests::Flags)
bool FAshfallRadioQueueVoiceSerialization::RunTest(const FString& Parameters)
{
	FAshfallRadioQueue Radio;
	Radio.VoiceDuration = [](const FString& Clip) -> float
	{
		return Clip == TEXT("clip_one.wav") ? 9.0f : 4.0f;
	};
	TestTrue(TEXT("first line shows immediately"), Radio.Say(TEXT("First line."), TEXT("Warden Ossa"), 0.f, TEXT("tag1"), true, TEXT("clip_one.wav")));
	const uint64 Seq1 = Radio.Sequence();
	TestEqualSensitive(TEXT("first voice clip"), Radio.VoiceClip(), FString(TEXT("clip_one.wav")));
	TestFalse(TEXT("second line queues behind first"), Radio.Say(TEXT("Second line."), TEXT("Warden Ossa"), 0.6f, TEXT("tag2"), false, TEXT("clip_two.wav")));
	TestEqual(TEXT("holds past default 5s while 9s clip plays"), Radio.Tick(6.0f, true), false);
	TestEqualSensitive(TEXT("still on first clip"), Radio.VoiceClip(), FString(TEXT("clip_one.wav")));
	TestEqual(TEXT("sequence unchanged"), Radio.Sequence(), Seq1);
	TestTrue(TEXT("finishes after clip duration + 0.6s padding"), Radio.Tick(4.0f, true));
	TestFalse(TEXT("in 0.6s gap before second line"), Radio.Showing());
	TestTrue(TEXT("gap finishes and second line shows"), Radio.Tick(0.7f, true));
	TestTrue(TEXT("sequence incremented"), Radio.Sequence() > Seq1);
	TestEqualSensitive(TEXT("second voice clip active"), Radio.VoiceClip(), FString(TEXT("clip_two.wav")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallStashLockerMoves, "Ashfall.Stash.LockerMovesAreAtomicAndRespectPackLimits", AshfallTests::Flags)
bool FAshfallStashLockerMoves::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog Catalog;
	if (!AshfallCoreTests::City(*this, Catalog)) return false;
	using FChange = FAshfallShopModel::FChange;
	FAshfallShopModel Pack;
	Pack.Initialize(Catalog.Items, 0);
	FAshfallStashModel Stash(2);
	Pack.Restore(0, 0, 0, { FChange(TEXT("scrap_coil"), 5), FChange(TEXT("scrap_alloy"), 3), FChange(TEXT("copper_filament"), 1) });
	FString Reason;
	TestFalse(TEXT("too many"), Stash.Store(Pack, TEXT("scrap_coil"), 6, Reason));
	TestEqualSensitive(TEXT("not carried"), Reason, FString(TEXT("not_carried")));
	TestTrue(TEXT("store coil"), Stash.Store(Pack, TEXT("scrap_coil"), 5, Reason));
	TestEqual(TEXT("pack coil"), Pack.Quantity(TEXT("scrap_coil")), 0);
	TestEqual(TEXT("stash coil"), Stash.Quantity(TEXT("scrap_coil")), 5);
	TestTrue(TEXT("store alloy"), Stash.Store(Pack, TEXT("scrap_alloy"), 1, Reason));
	TestFalse(TEXT("two stacks fill a two-slot locker"), Stash.Store(Pack, TEXT("copper_filament"), 1, Reason));
	TestEqualSensitive(TEXT("locker full"), Reason, FString(TEXT("locker_full")));
	TestEqual(TEXT("a refused store changes nothing"), Pack.Quantity(TEXT("copper_filament")), 1);
	TestTrue(TEXT("an existing stack takes more without a new slot"), Stash.Store(Pack, TEXT("scrap_alloy"), 2, Reason));
	TestTrue(TEXT("take"), Stash.Take(Pack, TEXT("scrap_coil"), 2, Reason));
	TestEqual(TEXT("pack after take"), Pack.Quantity(TEXT("scrap_coil")), 2);
	TestEqual(TEXT("stash after take"), Stash.Quantity(TEXT("scrap_coil")), 3);
	const FAshfallItemSpec* Capped = Catalog.Items.FindByPredicate([](const FAshfallItemSpec& I) { return I.MaxStack > 0 && I.MaxStack < 50; });
	if (TestNotNull(TEXT("a capped item"), Capped))
	{
		FAshfallShopModel P2;
		P2.Initialize(Catalog.Items, 0);
		P2.Restore(0, 0, 0, {});
		FAshfallStashModel S2(4);
		S2.Restore({ FAshfallItemStack(Capped->Id, Capped->MaxStack + 3) });
		TestFalse(TEXT("cap refuses take"), S2.Take(P2, Capped->Id, Capped->MaxStack + 1, Reason));
		TestEqual(TEXT("pack unchanged"), P2.Quantity(Capped->Id), 0);
		TestEqual(TEXT("stash unchanged"), S2.Quantity(Capped->Id), Capped->MaxStack + 3);
		TestEqual(TEXT("takeable"), S2.TakeableCount(P2, Capped->Id), Capped->MaxStack);
	}
	FAshfallStashModel S3(1);
	const TArray<FName> Skipped = S3.Restore({ FAshfallItemStack(TEXT("scrap_coil"), 2), FAshfallItemStack(TEXT("scrap_alloy"), 1), FAshfallItemStack(TEXT("no_such_item"), 4) },
		[&Catalog](FName Id) { return Catalog.FindItem(Id) != nullptr; });
	TestTrue(TEXT("skipped unknown"), Skipped.Num() == 1 && Skipped[0] == FName(TEXT("no_such_item")));
	TestEqual(TEXT("stacks beyond the capacity are kept"), S3.SlotsUsed(), 2);
	return true;
}

#endif
