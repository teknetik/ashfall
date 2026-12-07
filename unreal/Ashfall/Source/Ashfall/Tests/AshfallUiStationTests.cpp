// Ashfall.Ui.Station*: the station and system screens' rules without a world (UI/Stations/AshfallStationModels).
// Translations: Unity MerchantPanelTests.InventoryAndSearchDriveSellListWithoutFabricatingStock (search + category over the
// counter's lists), the TradeStationKit.PackReadout figures, LootPanel's take texts (LootTests.CacheCollectsWhatFitsAndKeeps
// TheRest / CacheTakesPartialStacksWithinWeightCapacity seen through the window), StashPanel.StoreMany and the locker's
// 60-stack rule (HomeJournalHotbarTests.LockerMovesAreAtomicAndRespectPackLimits for the window half), the sector grid
// (LatticeTerminalTests.LatticeGridPresenterBuildsArcsTwoLevelNodesLinkedAndUnavailableStates: linked and unavailable
// states), the video keep-or-revert preview (GameSettings), photo mode's PhotoControls steps, the knock-down card, and the
// bench HUD read from a detached Steady Hands grip job.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Assembly/AshfallAssemblySession.h"
#include "Assembly/AshfallBenchState.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallStashModel.h"
#include "UI/Stations/AshfallStationModels.h"

namespace AshfallUiStationTests
{
	using namespace AshfallStations;

	FAshfallItemSpec Item(const TCHAR* Id, const TCHAR* Name, int32 Buy, int32 Sell, TArray<FString> Tags = {}, int32 MaxStack = 0, float Kg = 0.5f)
	{
		FAshfallItemSpec S;
		S.Id = FName(Id);
		S.Name = Name;
		S.BuyPrice = Buy;
		S.SellPrice = Sell;
		S.Tags = Tags;
		S.MaxStack = MaxStack;
		S.WeightKg = Kg;
		return S;
	}
}

using namespace AshfallUiStationTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationCounterSearch, "Ashfall.Ui.StationCounterSearchAndCategoriesDriveTheLists", AshfallTests::Flags)
bool FAshfallUiStationCounterSearch::RunTest(const FString& Parameters)
{
	FAshfallItemSpec Plate = Item(TEXT("plate"), TEXT("Armour Plate"), 20, 5, { TEXT("armour") });
	Plate.Description = TEXT("A bolted liner");
	const FAshfallItemSpec Water = Item(TEXT("water"), TEXT("Water"), 4, 2, { TEXT("consumable") });
	FAshfallShopModel Pack;
	TestTrue(TEXT("pack"), Pack.Initialize({ Plate, Water }, 25));
	const FAshfallShopProfile Profile;
	TestEqual(TEXT("nothing carried: nothing to sell"), FAshfallMerchantStock::Items(Pack, Profile, true).Num(), 0);
	FString Why;
	TestTrue(TEXT("grant"), Pack.Grant(TEXT("plate"), 1, 0, Why));
	const TArray<const FAshfallItemSpec*> Sell = Filter(FAshfallMerchantStock::Items(Pack, Profile, true), TEXT(" BOLTED "), TEXT("Equipment"));
	TestEqual(TEXT("search reads the description, trimmed, any case"), Sell.Num(), 1);
	TestEqualSensitive(TEXT("the plate"), Sell.Num() ? Sell[0]->Id.ToString() : FString(), FString(TEXT("plate")));
	const TArray<const FAshfallItemSpec*> Buy = Filter(FAshfallMerchantStock::Items(Pack, Profile, false), TEXT("water"), TEXT("All"));
	TestEqual(TEXT("buy search by name"), Buy.Num(), 1);
	TestEqual(TEXT("a category with no match is empty"), Filter(FAshfallMerchantStock::Items(Pack, Profile, false), FString(), TEXT("Implants")).Num(), 0);
	// Unity MerchantStock.Category.
	TestEqualSensitive(TEXT("armour is Equipment"), Category(Plate), FString(TEXT("Equipment")));
	TestEqualSensitive(TEXT("consumable is Supplies"), Category(Water), FString(TEXT("Supplies")));
	TestEqualSensitive(TEXT("weapon_mod is Mods"), Category(Item(TEXT("m"), TEXT("M"), 1, 1, { TEXT("weapon_mod"), TEXT("weapon") })), FString(TEXT("Mods")));
	TestEqualSensitive(TEXT("untagged is Parts"), Category(Item(TEXT("p"), TEXT("P"), 1, 1)), FString(TEXT("Parts")));
	// Stat bars.
	FAshfallConsumableSpec Flask;
	Flask.RestoreWater = 35.f;
	const TArray<FStatBar> Bars = CounterBars(Item(TEXT("flask"), TEXT("Flask"), 4, 2, {}, 10), &Flask, 3, false);
	TestEqual(TEXT("water and stack bars"), Bars.Num(), 2);
	TestEqualSensitive(TEXT("WATER +35"), Bars.Num() ? Bars[0].Label + TEXT(" ") + Bars[0].Value : FString(), FString(TEXT("WATER +35")));
	TestEqualSensitive(TEXT("STACK 3 / 10"), Bars.Num() > 1 ? Bars[1].Value : FString(), FString(TEXT("3 / 10")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationPackReadout, "Ashfall.Ui.StationPackReadoutSaysSlotsWeightAndOver", AshfallTests::Flags)
bool FAshfallUiStationPackReadout::RunTest(const FString& Parameters)
{
	const FPackReadout R = Pack(19.7f, 10, 40, 30.f, 44.f, 30.f, true);
	TestEqualSensitive(TEXT("slots"), R.Slots, FString(TEXT("10 / 40 SLOTS")));
	TestEqualSensitive(TEXT("pack weight"), R.Pack, FString(TEXT("19.7 / 30 kg")));
	TestEqualSensitive(TEXT("carry over"), R.Carry, FString(TEXT("44.0 / 30 kg OVER")));
	TestTrue(TEXT("carry over flag"), R.bCarryOver);
	TestFalse(TEXT("pack not over"), R.bPackOver);
	TestTrue(TEXT("meter"), FMath::IsNearlyEqual(R.PackFill, 19.7f / 30.f, 1e-4f));
	const FPackReadout Over = Pack(31.f, 41, 40, 30.f, 20.f, 46.f, true);
	TestEqualSensitive(TEXT("slots over"), Over.Slots, FString(TEXT("41 / 40 SLOTS OVER")));
	TestEqualSensitive(TEXT("pack over"), Over.Pack, FString(TEXT("31.0 / 30 kg OVER")));
	TestEqualSensitive(TEXT("no character"), Pack(2.4f, 0, 0, 0.f, 0.f, 0.f, false).Slots, FString(TEXT("PACK")));
	TestTrue(TEXT("refusal reads amber"), LooksRefused(TEXT("Your pack is full: Scrap ×2 stays in the cache.")));
	TestFalse(TEXT("info reads cyan"), LooksRefused(TEXT("Took 2 × Scrap Coil.")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationLoot, "Ashfall.Ui.StationLootTakesWhatFitsAndSaysWhatStays", AshfallTests::Flags)
bool FAshfallUiStationLoot::RunTest(const FString& Parameters)
{
	FAshfallItemSpec Coil = Item(TEXT("scrap_coil"), TEXT("Scrap Coil"), 2, 1, {}, 3);
	FAshfallItemSpec Cap = Item(TEXT("micro_capacitor"), TEXT("Micro Capacitor"), 12, 3, {}, 10);
	Cap.Rarity = EAshfallItemRarity::Uncommon;
	FAshfallShopModel Shop;
	TestTrue(TEXT("pack"), Shop.Initialize({ Coil, Cap }, 25));
	FAshfallSalvageContents Contents({ FAshfallItemStack(TEXT("scrap_coil"), 5), FAshfallItemStack(TEXT("micro_capacitor"), 1) });
	FAshfallLootWindow W;
	W.Source = TEXT("Scrap heap");
	W.Contents = &Contents;
	W.Shop = &Shop;
	TestEqualSensitive(TEXT("heading"), W.Heading(), FString(TEXT("SCRAP HEAP")));
	TestEqualSensitive(TEXT("counts"), W.Counts(), FString(TEXT("· 2 stacks · 6 items")));
	const TArray<FAshfallItemStack> In = W.Inside();
	TestEqualSensitive(TEXT("rarest first"), In.Num() ? In[0].ItemId.ToString() : FString(), FString(TEXT("micro_capacitor")));
	TestEqualSensitive(TEXT("selection line"), W.SelectionLine(TEXT("micro_capacitor")), FString(TEXT("Micro Capacitor · 1 in the cache · 0.5 kg each")));

	const FAshfallLootWindow::FResult One = W.Take(TEXT("scrap_coil"), 1);
	TestEqual(TEXT("took one"), One.Units, 1);
	TestEqualSensitive(TEXT("took one text"), One.Text, FString(TEXT("Took 1 × Scrap Coil.")));
	TestFalse(TEXT("not refused"), One.bRefused);
	const FAshfallLootWindow::FResult Stack = W.Take(TEXT("scrap_coil"), MAX_int32);
	TestEqual(TEXT("the stack cap leaves two"), Stack.Units, 2);
	TestTrue(TEXT("partial reads amber"), Stack.bRefused);
	TestEqualSensitive(TEXT("partial text"), Stack.Text, FString(TEXT("Took 2 × Scrap Coil. Your pack is full: 2 stay in the cache.")));
	const FAshfallLootWindow::FResult Full = W.Take(TEXT("scrap_coil"), 1);
	TestEqual(TEXT("nothing more fits"), Full.Units, 0);
	TestEqualSensitive(TEXT("stack full text"), Full.Text, FString(TEXT("Your pack cannot hold more Scrap Coil (limit 3). It stays in the cache.")));
	const FAshfallLootWindow::FResult All = W.TakeAll();
	TestEqual(TEXT("take all moves the capacitor"), All.Units, 1);
	TestFalse(TEXT("coil still inside"), All.bEmptied);
	TestEqualSensitive(TEXT("take all text"), All.Text, FString(TEXT("Took Micro Capacitor ×1. Your pack is full: Scrap Coil ×2 stays in the cache.")));
	FString Why;
	TestTrue(TEXT("make room"), Shop.Remove(TEXT("scrap_coil"), 3, Why));
	const FAshfallLootWindow::FResult Last = W.TakeAll();
	TestTrue(TEXT("emptied"), Last.bEmptied);
	TestEqualSensitive(TEXT("emptied text"), Last.Text, FString(TEXT("Took everything: Scrap Coil ×2.")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationLocker, "Ashfall.Ui.StationLockerStoresWholeStacksSkipsLockedAndStopsAtSixty", AshfallTests::Flags)
bool FAshfallUiStationLocker::RunTest(const FString& Parameters)
{
	TArray<FAshfallItemSpec> Items;
	for (int32 I = 0; I < 62; ++I)
	{
		Items.Add(Item(*FString::Printf(TEXT("part_%02d"), I), *FString::Printf(TEXT("Part %02d"), I), 1, 1, { TEXT("salvage") }));
	}
	FAshfallShopModel Shop;
	TestTrue(TEXT("pack"), Shop.Initialize(Items, 25));
	FString Why;
	TArray<TPair<FName, int32>> Candidates;
	for (int32 I = 0; I < 62; ++I)
	{
		const FName Id(*FString::Printf(TEXT("part_%02d"), I));
		Shop.Grant(Id, 2, 0, Why);
		Candidates.Add(TPair<FName, int32>(Id, 2));
	}
	FAshfallStashModel Stash;
	TestEqual(TEXT("the locker holds 60 stacks"), Stash.GetSlotCapacity(), 60);
	auto NameOf = [&Shop](FName Id) { return Shop.Spec(Id) ? Shop.Spec(Id)->Name : Id.ToString(); };
	const FStoreMany R = StoreMany(Candidates, [](FName Id) { return Id == FName(TEXT("part_00")); },
		[&Shop, &Stash](FName Id, int32 N, FString& OutReason) { return Stash.Store(Shop, Id, N, OutReason); }, Stash.GetSlotCapacity(), TEXT("salvage"),
		TEXT("No salvage or crafting parts in your pack."), NameOf);
	TestEqual(TEXT("60 kinds stored"), R.Kinds, 60);
	TestEqual(TEXT("120 units"), R.Units, 120);
	TestEqual(TEXT("locker full"), Stash.SlotsUsed(), 60);
	TestEqual(TEXT("the locked kind stays in the pack"), Shop.Quantity(TEXT("part_00")), 2);
	TestEqual(TEXT("the 62nd kind stays too"), Shop.Quantity(TEXT("part_61")), 2);
	TestEqualSensitive(TEXT("text"), R.Text, FString(TEXT("Stored 120 items of salvage (60 kinds) in the locker. The locker filled up before the rest. 1 locked kind stays in your pack (Part 00).")));
	const FStoreMany Again = StoreMany({ TPair<FName, int32>(TEXT("part_61"), 2) }, [](FName) { return false; },
		[&Shop, &Stash](FName Id, int32 N, FString& OutReason) { return Stash.Store(Shop, Id, N, OutReason); }, 60, TEXT("items"), TEXT("Your pack is empty."), NameOf);
	TestTrue(TEXT("full locker refuses"), Again.bRefused);
	TestEqualSensitive(TEXT("full text"), Again.Text, FString(TEXT("The locker is full (60 stacks).")));
	TestEqualSensitive(TEXT("nothing"), StoreMany({}, [](FName) { return false; }, [](FName, int32, FString&) { return true; }, 60, TEXT("items"), TEXT("Your pack is empty."), NameOf).Text, FString(TEXT("Your pack is empty.")));
	FAshfallItemSpec Scrap = Items[3];
	Scrap.bSellOnly = true;   // Unity ShopModel.BuysAsSalvage: sell-only, tradeable, worth something
	TestTrue(TEXT("salvage a trader buys is salvage"), IsSalvage(&Scrap, false, false, nullptr));
	TestFalse(TEXT("an item no trader buys as salvage and no schematic takes is not"), IsSalvage(&Items[3], false, false, nullptr));
	TestFalse(TEXT("a consumable is never salvage"), IsSalvage(&Items[3], true, false, nullptr));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationGrid, "Ashfall.Ui.StationGridLinksSectorsAndConfirmsRelayTravel", AshfallTests::Flags)
bool FAshfallUiStationGrid::RunTest(const FString& Parameters)
{
	TArray<FAshfallTravelNode> Destinations;
	for (const TCHAR* N : { TEXT("Crosswind Reach"), TEXT("Drywater Works"), TEXT("Beacon Dunes") })
	{
		FAshfallTravelNode Node;
		Node.Id = FString(N).Replace(TEXT(" "), TEXT("_")).ToLower();
		Node.Name = N;
		Node.Description = TEXT("A sector.");
		Destinations.Add(Node);
	}
	FAshfallSectorGrid Grid;
	Grid.Open(Destinations, { TEXT("berms_mid") }, 1.f);
	TestEqual(TEXT("three sectors and one relay"), Grid.Nodes().Num(), 4);
	FString Notice;
	TestTrue(TEXT("nothing before the signal"), Grid.Select(0, Notice) == FAshfallSectorGrid::ESelect::Ignored);
	Grid.Tick(0.5f);
	TestFalse(TEXT("half way"), Grid.Ready());
	Grid.Tick(0.6f);
	TestTrue(TEXT("signal in"), Grid.Ready());
	TestTrue(TEXT("link a sector"), Grid.Select(0, Notice) == FAshfallSectorGrid::ESelect::Linked);
	TestEqualSensitive(TEXT("link notice"), Notice, FString(TEXT("Link established to Crosswind Reach.")));
	TestEqualSensitive(TEXT("linked"), Grid.Linked(), FString(TEXT("crosswind_reach")));
	TestTrue(TEXT("a relay asks first"), Grid.Select(3, Notice) == FAshfallSectorGrid::ESelect::ConfirmTravel);
	TestEqualSensitive(TEXT("pending"), Grid.PendingTravel(), FString(TEXT("berms_mid")));
	Grid.CancelTravel();
	TestTrue(TEXT("Esc goes back"), Grid.PendingTravel().IsEmpty());
	Grid.Select(3, Notice);
	TestEqualSensitive(TEXT("confirm gives the terminal"), Grid.ConfirmTravel(), FString(TEXT("berms_mid")));
	Grid.SetCombatBlock(TEXT("A droid is on you."));
	TestTrue(TEXT("relay locked in combat"), Grid.Nodes()[3].bUnavailable);
	TestFalse(TEXT("sectors stay open"), Grid.Nodes()[1].bUnavailable);
	TestTrue(TEXT("refused"), Grid.Select(3, Notice) == FAshfallSectorGrid::ESelect::Unavailable);
	TestEqualSensitive(TEXT("amber reason"), Notice, FString(TEXT("A droid is on you.")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationVideo, "Ashfall.Ui.StationVideoPreviewKeepsOrRevertsAfterFifteenSeconds", AshfallTests::Flags)
bool FAshfallUiStationVideo::RunTest(const FString& Parameters)
{
	FAshfallVideoPreview P;
	P.Confirmed.Shadows = 3;
	P.Draft = P.Confirmed;
	TestFalse(TEXT("nothing to apply"), P.Apply(0.0));
	P.Draft.Shadows = 1;
	TestTrue(TEXT("changes"), P.HasChanges());
	TestTrue(TEXT("apply starts the preview"), P.Apply(100.0));
	TestEqual(TEXT("15 s"), P.SecondsRemaining(100.0), 15);
	TestEqual(TEXT("ceil"), P.SecondsRemaining(100.2), 15);
	TestTrue(TEXT("meter"), FMath::IsNearlyEqual(P.Fraction(107.5), 0.5f, 1e-3f));
	TestFalse(TEXT("not yet"), P.Tick(114.9));
	TestTrue(TEXT("the timeout reverts"), P.Tick(115.0));
	TestEqual(TEXT("back to the confirmed shadows"), P.Draft.Shadows, 3);
	TestEqualSensitive(TEXT("revert message"), P.Message, FString(TEXT("Previous video settings restored.")));
	P.Draft.Shadows = 0;
	TestTrue(TEXT("apply again"), P.Apply(200.0));
	TestTrue(TEXT("keep"), P.Keep());
	TestEqual(TEXT("kept"), P.Confirmed.Shadows, 0);
	TestEqualSensitive(TEXT("keep message"), P.Message, FString(TEXT("Video settings saved.")));
	TestFalse(TEXT("nothing previewing"), P.Tick(1000.0));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationPhoto, "Ashfall.Ui.StationPhotoControlsStepAsUnity", AshfallTests::Flags)
bool FAshfallUiStationPhoto::RunTest(const FString& Parameters)
{
	FAshfallPhotoControls C;
	TestEqual(TEXT("eleven rows"), FAshfallPhotoControls::RowCount(), 11);
	C.MoveSelection(-1);
	TestTrue(TEXT("wraps to Exit"), C.SelectedRow() == EPhotoRow::Exit);
	TestTrue(TEXT("fov +1"), C.Adjust(EPhotoRow::FieldOfView, 1, false) && FMath::IsNearlyEqual(C.FieldOfView, 51.f));
	C.FieldOfView = 89.f;
	C.Adjust(EPhotoRow::FieldOfView, 1, true);
	TestTrue(TEXT("clamped at 90"), FMath::IsNearlyEqual(C.FieldOfView, 90.f));
	TestFalse(TEXT("no change at the end"), C.Adjust(EPhotoRow::FieldOfView, 1, false));
	C.Adjust(EPhotoRow::Exposure, -1, false);
	TestEqualSensitive(TEXT("exposure text"), C.Value(EPhotoRow::Exposure), FString(TEXT("-0.1 EV")));
	C.Hour = 23.9f;
	C.Adjust(EPhotoRow::TimeOfDay, 1, false);
	TestTrue(TEXT("time wraps"), C.Hour < 1.f);
	TestTrue(TEXT("dof toggles"), C.Adjust(EPhotoRow::DepthOfField, -1, false) && C.bDepthOfField);
	TestEqualSensitive(TEXT("aperture"), C.Value(EPhotoRow::Aperture), FString(TEXT("f/4.0")));
	TestEqualSensitive(TEXT("labels"), FAshfallPhotoControls::Label(EPhotoRow::Player), FString(TEXT("Colonist")));
	TestFalse(TEXT("actions do not adjust"), C.Adjust(EPhotoRow::Capture, 1, false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationKnockdown, "Ashfall.Ui.StationKnockdownCardGroupsWhatWasLost", AshfallTests::Flags)
bool FAshfallUiStationKnockdown::RunTest(const FString& Parameters)
{
	FAshfallShopModel Shop;
	TArray<FAshfallItemSpec> Items;
	for (int32 I = 0; I < 8; ++I) { Items.Add(Item(*FString::Printf(TEXT("i%d"), I), *FString::Printf(TEXT("Item %d"), I), 1, 1)); }
	Shop.Initialize(Items, 0);
	FKnockdown D;
	for (int32 I = 0; I < 8; ++I) { D.Lost.Add(FAshfallItemStack(FName(*FString::Printf(TEXT("i%d"), I)), 1)); }
	D.Lost.Add(FAshfallItemStack(TEXT("i0"), 2));
	D.Returning.Add(TEXT("i7"));
	const FKnockdownCard Card = KnockdownCard(D, &Shop, false);
	TestEqual(TEXT("six rows"), Card.Rows.Num(), 6);
	TestEqual(TEXT("grouped count"), Card.Rows[0].Key, 3);
	TestEqualSensitive(TEXT("and 2 more"), Card.More, FString(TEXT("and 2 more")));
	TestTrue(TEXT("found names the re-drop"), Card.Found.EndsWith(TEXT("Also re-dropped: Item 7.")));
	TestEqual(TEXT("compact keeps three"), KnockdownCard(D, &Shop, true).Rows.Num(), 3);
	const FKnockdownCard None = KnockdownCard(FKnockdown(), &Shop, false);
	TestTrue(TEXT("nothing lost"), None.bEmpty);
	TestTrue(TEXT("no recovery line"), None.Found.IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationBenchHud, "Ashfall.Ui.StationBenchHudReadsTheJob", AshfallTests::Flags)
bool FAshfallUiStationBenchHud::RunTest(const FString& Parameters)
{
	const TSharedRef<FAshfallAssemblyRecipeData> Recipe = MakeShared<FAshfallAssemblyRecipeData>();
	FString Error;
	if (!FAshfallAssemblyRecipeData::LoadFile(FAshfallAssemblyRecipeData::DataPath(TEXT("assembly_grip_stabilised_pistol")), *Recipe, Error))
	{
		AddError(Error);
		return false;
	}
	TArray<FAshfallBenchLayout> All;
	if (!FAshfallBenchLayout::LoadAll(FAshfallBenchLayout::DataPath(), All, Error))
	{
		AddError(Error);
		return false;
	}
	const FAshfallBenchLayout* L = All.FindByPredicate([](const FAshfallBenchLayout& X) { return X.InstancePath == TEXT("Steady Hands bench"); });
	if (!L)
	{
		AddError(TEXT("no Steady Hands bench"));
		return false;
	}
	FAshfallBenchState Bench(MakeShared<FAshfallBenchLayout>(*L));
	FAshfallAssemblySession Session(Recipe, nullptr, &Bench);
	Session.FirstBuildOverride = false;
	TestTrue(TEXT("opens detached"), Session.Open(true));
	const FBenchHud H = BenchHud(Session, FString());
	TestEqual(TEXT("stage 1"), H.StageIndex, 0);
	TestTrue(TEXT("stage line"), H.Stage.StartsWith(TEXT("Stage 1 of ")));
	TestTrue(TEXT("steps listed"), H.Steps.Num() > 0);
	TestTrue(TEXT("one step is the next"), H.Steps.ContainsByPredicate([](const FBenchStep& S) { return S.Look == EStepLook::Active; }));
	TestFalse(TEXT("a prompt"), H.Prompt.IsEmpty());
	TestFalse(TEXT("verb help"), H.Verb.IsEmpty());
	TestEqual(TEXT("no faults"), H.Faults, 0);
	TestFalse(TEXT("a grade"), H.Grade.IsEmpty());
	const TOptional<FAshfallAssemblyActionRef> Next = Session.NextAction();
	if (Next.IsSet())
	{
		Session.RaiseFault(*Next, Next->Action->Faults.Num() ? Next->Action->Faults[0].Kind : FString(TEXT("slip")));
		TestEqual(TEXT("a fault counts"), BenchHud(Session, FString()).Faults, Session.Job()->Faults());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationCounterNanoBar, "Ashfall.Ui.StationCounterNanoBar", AshfallTests::Flags)
bool FAshfallUiStationCounterNanoBar::RunTest(const FString& Parameters)
{
	FAshfallItemSpec Spec = Item(TEXT("nanostim"), TEXT("Nanostim"), 5, 2, { TEXT("consumable"), TEXT("nano") }, 20, 0.15f);
	FAshfallConsumableSpec Cons;
	Cons.ItemId = TEXT("nanostim");
	Cons.RestoreNano = 60.f;
	Cons.OverclockSeconds = 10.f;
	Cons.OverclockRegen = 0.4f;
	const TArray<FStatBar> Bars = CounterBars(Spec, &Cons, 0, false);
	const FStatBar* NanoBar = Bars.FindByPredicate([](const FStatBar& B) { return B.Label == TEXT("NANO"); });
	if (!TestNotNull(TEXT("NANO bar emitted"), NanoBar))
	{
		return false;
	}
	TestEqualSensitive(TEXT("+60 value"), NanoBar->Value, FString(TEXT("+60")));
	return true;
}

#endif
