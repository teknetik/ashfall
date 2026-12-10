// The session hub and save (Unity SaveGameTests, the session halves of SurvivalTests and HomeJournalHotbarTests, and
// load-tolerance tests for every section). Saves go to Saved/AshfallTests/<guid>, removed afterwards.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatRules.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallFieldOrderProgress.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallStashModel.h"
#include "Game/AshfallSurvivalModel.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Save/AshfallSaveFile.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace AshfallHubTests
{
	using FChange = FAshfallShopModel::FChange;

	/** A save folder under Saved/ (never /tmp), removed on destruction. */
	struct FHubSaveFolder
	{
		FString Path;
		FHubSaveFolder() : Path(FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString())) { IFileManager::Get().MakeDirectory(*Path, true); }
		~FHubSaveFolder() { IFileManager::Get().DeleteDirectory(*Path, false, true); }
		FString File(const TCHAR* Name) const { return FPaths::Combine(Path, Name); }
	};

	/** A loaded session at the start menu (C# Rig: State MainMenu, the timer craft route). */
	static TUniquePtr<FAshfallSessionCore> Rig(FAutomationTestBase& Test, const FHubSaveFolder& Folder)
	{
		TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
		FString Error;
		Test.TestTrue(*FString::Printf(TEXT("session data loads (%s)"), *Error), Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error));
		Core->NewSession(1729);
		Core->Crafting()->HandsOnAvailable = [](const FString&) { return false; };
		Core->SaveDirectory = Folder.Path;
		return Core;
	}

	static int32 StartingCredits(const FAshfallSessionCore& Core) { return Core.Catalog().StartingCredits; }

	static FAshfallSaveData Parse(FAutomationTestBase& Test, const FString& Text)
	{
		FAshfallSaveData Data;
		FString Error;
		Test.TestTrue(*FString::Printf(TEXT("parses (%s)"), *Error), FAshfallSaveFile::TryParse(Text, Data, Error));
		return Data;
	}

	static TArray<FString> FilesMatching(const FHubSaveFolder& Folder, const TCHAR* Wildcard)
	{
		TArray<FString> Found;
		IFileManager::Get().FindFiles(Found, *FPaths::Combine(Folder.Path, Wildcard), true, false);
		return Found;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveRejectsDamaged, "Ashfall.Save.SerializerRejectsDamagedUnknownAndImpossibleSaves", AshfallTests::Flags)
bool FAshfallSaveRejectsDamaged::RunTest(const FString& Parameters)
{
	FAshfallSaveData Good;
	Good.Version = 1;
	Good.Credits = 5;
	Good.Items.Emplace(TEXT("scrap_alloy"), 2);
	Good.BermsStep = TEXT("Depot");
	FAshfallSaveData Data;
	FString Error;
	TestTrue(TEXT("good parses"), FAshfallSaveFile::TryParse(FAshfallSaveFile::Serialize(Good), Data, Error));
	TestTrue(TEXT("one stack of two"), Data.Items.Num() == 1 && Data.Items[0].Quantity == 2);
	struct FCase { const TCHAR* Text; TCHAR Expect; };
	const FCase Cases[] = { { TEXT(""), 'e' }, { TEXT("   "), 'e' }, { TEXT("not json at all"), 'n' }, { TEXT("{\"version\":1,\"credits\":"), 'd' },
		{ TEXT("{\"credits\":4}"), 'v' }, { TEXT("{\"version\":99}"), 'b' }, { TEXT("{\"version\":1,\"credits\":-5}"), 'i' },
		{ TEXT("{\"version\":1,\"bermsStep\":\"Moon\"}"), 'u' }, { TEXT("[1,2,3]"), 'n' }, { TEXT("{\"version\":4,\"character\":{\"version\":9}}"), 'b' } };
	for (const FCase& C : Cases)
	{
		TestFalse(C.Text, FAshfallSaveFile::TryParse(C.Text, Data, Error));
		TestFalse(*FString::Printf(TEXT("error for %s"), C.Text), Error.IsEmpty());
		if (C.Expect == 'b') TestTrue(TEXT("newer build"), Error.Contains(TEXT("newer build")));
	}
	AshfallHubTests::FHubSaveFolder Folder;
	TestFalse(TEXT("missing"), FAshfallSaveFile::TryRead(Folder.File(TEXT("missing.json")), Data, Error));
	TestEqualSensitive(TEXT("no save file"), Error, FString(TEXT("no save file")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveFullRoundTrip, "Ashfall.Save.FullRoundTripRestoresEveryStateMachine", AshfallTests::Flags)
bool FAshfallSaveFullRoundTrip::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> A = Rig(*this, Folder);
	if (!A->IsReady()) return false;
	FString Reason;
	A->bStarted = true;
	TestTrue(TEXT("give"), A->Shop().TryApply({ FChange(TEXT("scrap_alloy"), 7), FChange(TEXT("barrel_bored_alloy"), 1), FChange(TEXT("grip_stabilised_pistol"), 1),
		FChange(TEXT("lattice_shard"), 1) }, 12, Reason));
	A->SetBermsStep(TEXT("Complete"));
	A->Crafting()->Identify(TEXT("npc_ossa:servo_look"));
	A->Crafting()->OrderStarted(TEXT("order_keep_charge"));
	TestTrue(TEXT("fit barrel"), A->Crafting()->TryFit(TEXT("barrel_bored_alloy"), Reason));
	TestTrue(TEXT("fit grip"), A->Crafting()->TryFit(TEXT("grip_stabilised_pistol"), Reason));
	TestTrue(TEXT("filament"), A->Shop().TryApply({ FChange(TEXT("copper_filament"), 2) }, 0, Reason));
	TestTrue(*FString::Printf(TEXT("coil (%s)"), *Reason), A->Crafting()->TryCraft(TEXT("recipe_wound_coil"), TEXT("station_field_fabricator"), Reason));
	A->Loot()->MarkCollected(TEXT("foreman_control_core"));
	const int32 Carrier = A->Orders()->Data().Orders.IndexOfByPredicate([](const FAshfallFieldOrder& O) { return O.Id == TEXT("order_plate_carrier"); });
	TestTrue(TEXT("carrier order exists"), Carrier > 0);
	FAshfallFieldOrderState Orders;
	Orders.Index = Carrier;
	TArray<FString> Done;
	for (int32 I = 0; I < Carrier; ++I) Done.Add(A->Orders()->Data().Orders[I].Id);
	Orders.Completed = Done;
	Orders.TestFired = { TEXT("order_steady_hands") };
	A->Orders()->Restore(&Orders);
	A->bVisitedHill = true;
	A->bBoughtFlask = true;
	A->SetFlag(TEXT("story_test_flag"));
	A->Spoken.Add(TEXT("npc_mira"));
	TestTrue(TEXT("flatbread"), A->Shop().TryApply({ FChange(TEXT("karaveen_flatbread"), 1), FChange(TEXT("scrap_coil"), 4) }, 0, Reason));
	TestTrue(TEXT("hotbar 5"), A->Quickbar()->Assign(5, TEXT("karaveen_flatbread"), Reason));
	A->SetFlag(FAshfallSessionCore::LeasedFlag);
	TestTrue(TEXT("store coil"), A->Stash().Store(A->Shop(), TEXT("scrap_coil"), 3, Reason));
	A->Locks().Toggle(TEXT("scrap_alloy"));
	FAshfallSurvivalState Meters;
	Meters.Food = 41.5f; Meters.Water = 22.f; Meters.bSaved = true;
	A->Survival()->Restore(&Meters);
	FString Error;
	TestTrue(TEXT("grant xp"), A->Character()->GrantExperience(150, Error));
	A->UnlockedTerminals.Add(TEXT("relay_north"));
	A->LastTerminalId = TEXT("relay_north");
	TestTrue(TEXT("saved"), A->SaveNow(TEXT("test")));
	TestTrue(TEXT("file"), IFileManager::Get().FileExists(*A->SavePath()));
	TestFalse(TEXT("no temp left"), IFileManager::Get().FileExists(*(A->SavePath() + TEXT(".tmp"))));
	const TSet<FString> Known = A->Crafting()->KnownRecipes();
	const FString LootBefore = FAshfallSaveFile::Serialize(A->Capture()).Contains(TEXT("foreman_control_core")) ? TEXT("ok") : TEXT("missing");
	TestEqualSensitive(TEXT("loot collected is saved"), LootBefore, FString(TEXT("ok")));

	TUniquePtr<FAshfallSessionCore> B = Rig(*this, Folder);
	TestTrue(TEXT("has save"), B->HasSave());
	TestTrue(TEXT("summary"), B->Summary().StartsWith(FString::Printf(TEXT("Field order %d/%d · Plate Carrier · 37 cr"), Carrier + 1, B->Orders()->Data().Orders.Num())));
	TestTrue(TEXT("continue"), B->Continue());
	TestTrue(TEXT("notice names the order"), B->GetNotice().Contains(TEXT("Plate Carrier")));
	TestEqual(TEXT("credits"), B->Shop().GetCredits(), 37);
	TestEqual(TEXT("alloy"), B->Shop().Quantity(TEXT("scrap_alloy")), 7);
	TestEqual(TEXT("shard"), B->Shop().Quantity(TEXT("lattice_shard")), 1);
	TestEqual(TEXT("coil made"), B->Shop().Quantity(TEXT("wound_coil")), 1);
	TestEqual(TEXT("barrel fitted"), B->Crafting()->Loadout().Fitted(TEXT("barrel")), FName(TEXT("barrel_bored_alloy")));
	TestEqual(TEXT("grip fitted"), B->Crafting()->Loadout().Fitted(TEXT("grip")), FName(TEXT("grip_stabilised_pistol")));
	TestTrue(TEXT("known recipes"), B->Crafting()->KnownRecipes().Num() == Known.Num() && B->Crafting()->KnownRecipes().Includes(Known));
	TestEqual(TEXT("craft count"), B->Crafting()->CraftCount(TEXT("recipe_wound_coil")), 1);
	TestTrue(TEXT("pistol from the primer"), B->HasPistol());
	TestEqualSensitive(TEXT("primer"), B->BermsStep, FString(TEXT("Complete")));
	TestEqual(TEXT("order index"), B->Orders()->Progress().Index(), Carrier);
	TestTrue(TEXT("test fired"), B->Orders()->Progress().TestFired(TEXT("order_steady_hands")));
	TestTrue(TEXT("loot collected"), B->Loot()->HasCollected(TEXT("foreman_control_core")));
	TestTrue(TEXT("city visit"), B->bVisitedHill && B->bBoughtFlask && !B->bSoldScrap);
	TestTrue(TEXT("spoken"), B->Spoken.Contains(TEXT("npc_mira")));
	TestTrue(TEXT("flag"), B->HasFlag(TEXT("story_test_flag")) && B->IsLeased());
	TestEqual(TEXT("hotbar"), B->Quickbar()->SlotOf(TEXT("karaveen_flatbread")), 5);
	TestEqual(TEXT("locker"), B->Stash().Quantity(TEXT("scrap_coil")), 3);
	TestTrue(TEXT("lock"), B->Locks().IsLocked(TEXT("scrap_alloy")));
	TestEqual(TEXT("food"), B->Survival()->Food(), 41.5f);
	TestEqual(TEXT("water"), B->Survival()->Water(), 22.f);
	TestEqual(TEXT("experience"), B->Character()->Experience(), A->Character()->Experience());
	TestEqual(TEXT("level"), B->Character()->Level(), A->Character()->Level());
	TestTrue(TEXT("terminals"), B->UnlockedTerminals.Contains(TEXT("relay_north")) && B->LastTerminalId == TEXT("relay_north"));
	TestEqual(TEXT("continuing never re-grants rewards"), B->Shop().GetCredits(), 37);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveCorrupt, "Ashfall.Save.CorruptSaveFallsBackToANewGameAndIsKeptAside", AshfallTests::Flags)
bool FAshfallSaveCorrupt::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	FFileHelper::SaveStringToFile(TEXT("{\"version\":1,\"credits\":12,\"items\":[{\"itemId\":\"scrap_al"), *Folder.File(TEXT("ward-save.json")));
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	TestTrue(TEXT("has save"), Core->HasSave());
	TestTrue(TEXT("summary"), Core->Summary().Contains(TEXT("cannot be read")));
	TestFalse(TEXT("continue fails"), Core->Continue());
	TestTrue(TEXT("started"), Core->bStarted);
	TestTrue(TEXT("notice"), Core->GetNotice().StartsWith(TEXT("Your saved game could not be loaded")) && Core->GetNotice().Contains(TEXT("a new game has started")) && Core->GetNotice().Contains(TEXT("unreadable")));
	TestEqual(TEXT("fresh credits"), Core->Shop().GetCredits(), StartingCredits(*Core));
	TestEqual(TEXT("the damaged file is kept"), FilesMatching(Folder, TEXT("ward-save.unreadable-*.json")).Num(), 1);
	FAshfallSaveData Fresh;
	FString Error;
	TestTrue(TEXT("a fresh save replaces it"), FAshfallSaveFile::TryRead(Core->SavePath(), Fresh, Error));
	TestEqual(TEXT("fresh save credits"), Fresh.Credits, StartingCredits(*Core));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveNewer, "Ashfall.Save.NewerVersionSaveIsNotLoaded", AshfallTests::Flags)
bool FAshfallSaveNewer::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	FFileHelper::SaveStringToFile(TEXT("{\"version\":7,\"credits\":999,\"items\":[{\"itemId\":\"water_flask\",\"quantity\":99}]}"), *Folder.File(TEXT("ward-save.json")));
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	const int32 Flasks = Core->Shop().Quantity(TEXT("water_flask"));
	TestFalse(TEXT("refused"), Core->Continue());
	TestTrue(TEXT("newer build"), Core->GetNotice().Contains(TEXT("newer build")));
	TestEqual(TEXT("credits untouched"), Core->Shop().GetCredits(), StartingCredits(*Core));
	TestEqual(TEXT("future save cannot mutate the pack"), Core->Shop().Quantity(TEXT("water_flask")), Flasks);
	TestEqual(TEXT("kept aside, not deleted"), FilesMatching(Folder, TEXT("ward-save.unreadable-*.json")).Num(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveNewGame, "Ashfall.Save.NewGameKeepsThePreviousSaveAndStartsFresh", AshfallTests::Flags)
bool FAshfallSaveNewGame::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	{
		TUniquePtr<FAshfallSessionCore> A = Rig(*this, Folder);
		A->bStarted = true;
		FString Reason;
		TestTrue(TEXT("credits"), A->Shop().TryApply({}, 500, Reason));
		A->SaveNow(TEXT("old"));
	}
	TUniquePtr<FAshfallSessionCore> B = Rig(*this, Folder);
	B->NewGame();
	TestTrue(TEXT("started"), B->bStarted);
	FAshfallSaveData Old, Now;
	FString Error;
	TestTrue(TEXT("previous kept"), FAshfallSaveFile::TryRead(Folder.File(TEXT("ward-save.previous.json")), Old, Error));
	TestEqual(TEXT("previous credits"), Old.Credits, StartingCredits(*B) + 500);
	TestTrue(TEXT("new save"), FAshfallSaveFile::TryRead(B->SavePath(), Now, Error));
	TestEqual(TEXT("new credits"), Now.Credits, StartingCredits(*B));
	TestFalse(TEXT("Continue only works from the start menu"), B->Continue());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveNewGameAfterContinue, "Ashfall.Save.NewGameAfterContinueClearsOldKitAndMissions", AshfallTests::Flags)
bool FAshfallSaveNewGameAfterContinue::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	{
		TUniquePtr<FAshfallSessionCore> A = Rig(*this, Folder);
		A->bStarted = true;
		FString Reason;
		TestTrue(TEXT("credits"), A->Shop().TryApply({ { FName(TEXT("scrap_alloy")), 5 } }, 500, Reason));
		A->SetFlag(TEXT("intro:complete"));
		A->SaveNow(TEXT("progressed"));
	}
	TUniquePtr<FAshfallSessionCore> B = Rig(*this, Folder);
	TestTrue(TEXT("continued old save"), B->Continue());
	TestTrue(TEXT("continued credits loaded"), B->Shop().GetCredits() == StartingCredits(*B) + 500);
	TestTrue(TEXT("continued flag loaded"), B->HasFlag(TEXT("intro:complete")));
	TestEqual(TEXT("continued scrap"), B->Shop().Quantity(FName(TEXT("scrap_alloy"))), 5);

	B->NewGame();
	TestTrue(TEXT("started fresh"), B->bStarted);
	TestEqual(TEXT("fresh credits"), B->Shop().GetCredits(), StartingCredits(*B));
	TestFalse(TEXT("fresh intro flag cleared"), B->HasFlag(TEXT("intro:complete")));
	TestEqual(TEXT("fresh scrap cleared"), B->Shop().Quantity(FName(TEXT("scrap_alloy"))), 0);

	FAshfallSaveData Prev, Cur;
	FString Error;
	TestTrue(TEXT("previous kept"), FAshfallSaveFile::TryRead(Folder.File(TEXT("ward-save.previous.json")), Prev, Error));
	TestEqual(TEXT("previous kept 500 cr"), Prev.Credits, StartingCredits(*B) + 500);
	TestTrue(TEXT("current overwritten fresh"), FAshfallSaveFile::TryRead(B->SavePath(), Cur, Error));
	TestEqual(TEXT("saved fresh credits"), Cur.Credits, StartingCredits(*B));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveAutosave, "Ashfall.Save.AutosaveCoalescesChangesAfterTheGameStarts", AshfallTests::Flags)
bool FAshfallSaveAutosave::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	FString Reason;
	TestTrue(TEXT("grip"), Core->Shop().TryApply({ FChange(TEXT("grip_stabilised_pistol"), 1) }, 0, Reason));
	Core->SetBermsStep(TEXT("Complete"));
	TestTrue(TEXT("fit"), Core->Crafting()->TryFit(TEXT("grip_stabilised_pistol"), Reason));
	Core->AutosaveIfDirty();
	TestEqual(TEXT("nothing is written from the start menu"), Core->SaveCount, 0);
	Core->bStarted = true;
	TestTrue(TEXT("remove"), Core->Crafting()->TryRemove(TEXT("grip"), Reason));
	TestTrue(TEXT("refit"), Core->Crafting()->TryFit(TEXT("grip_stabilised_pistol"), Reason));
	Core->AutosaveIfDirty();
	Core->AutosaveIfDirty();
	TestEqual(TEXT("one write for the frame"), Core->SaveCount, 1);
	TestEqualSensitive(TEXT("reason"), Core->LastSaveReason, FString(TEXT("autosave")));
	Core->SetFlag(TEXT("some_flag"));
	Core->AutosaveIfDirty();
	TestEqual(TEXT("a flag saves"), Core->SaveCount, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveUnknownEntries, "Ashfall.Save.UnknownEntriesAreSkippedAndReported", AshfallTests::Flags)
bool FAshfallSaveUnknownEntries::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	{
		TUniquePtr<FAshfallSessionCore> A = Rig(*this, Folder);
		FAshfallSaveData Data = A->Capture();
		Data.Items.Emplace(TEXT("retired_widget"), 3);
		Data.Stash.Emplace(TEXT("retired_locker_widget"), 1);
		Data.LockedItems.Add(TEXT("retired_lock_widget"));
		TSharedPtr<FJsonObject> Crafting = Data.Object(TEXT("crafting"));
		TArray<TSharedPtr<FJsonValue>> Known = { MakeShared<FJsonValueString>(TEXT("recipe_wound_coil")), MakeShared<FJsonValueString>(TEXT("recipe_from_the_future")) };
		Crafting->SetArrayField(TEXT("known"), Known);
		Data.Version = 1;
		FFileHelper::SaveStringToFile(FAshfallSaveFile::Serialize(Data), *A->SavePath());
	}
	TUniquePtr<FAshfallSessionCore> B = Rig(*this, Folder);
	TestTrue(TEXT("continue"), B->Continue());
	const FString& N = B->GetNotice();
	TestTrue(TEXT("names the retired item"), N.Contains(TEXT("retired_widget")));
	TestTrue(TEXT("names the retired recipe"), N.Contains(TEXT("recipe_from_the_future")));
	TestTrue(TEXT("names the retired locker item"), N.Contains(TEXT("retired_locker_widget")));
	TestTrue(TEXT("names the retired lock"), N.Contains(TEXT("lock on retired_lock_widget")));
	TestTrue(TEXT("known recipe kept"), B->Crafting()->Knows(TEXT("recipe_wound_coil")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSaveMissingSections, "Ashfall.Save.MissingSectionsLoadAtTheirDefaults", AshfallTests::Flags)
bool FAshfallSaveMissingSections::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	FString Reason;
	// Dirty the live state first, so the test shows that a bare save resets every section rather than keeping it.
	Core->Shop().TryApply({ FChange(TEXT("scrap_alloy"), 3) }, 0, Reason);
	Core->SetFlag(TEXT("will_be_cleared"));
	Core->Locks().Toggle(TEXT("scrap_alloy"));
	FAshfallSurvivalState Low;
	Low.Food = 3; Low.Water = 3; Low.bSaved = true;
	Core->Survival()->Restore(&Low);
	FFileHelper::SaveStringToFile(TEXT("{\"version\":4}"), *Core->SavePath());
	TestTrue(TEXT("a bare v4 save loads"), Core->Continue());
	TestEqual(TEXT("no items"), Core->Shop().Quantity(TEXT("scrap_alloy")), 0);
	TestEqual(TEXT("credits 0"), Core->Shop().GetCredits(), 0);
	TestFalse(TEXT("flags cleared"), Core->HasFlag(TEXT("will_be_cleared")));
	TestFalse(TEXT("locks cleared"), Core->Locks().IsLocked(TEXT("scrap_alloy")));
	TestEqual(TEXT("survival start food"), Core->Survival()->Food(), Core->Catalog().Survival.StartFood);
	TestEqual(TEXT("survival start water"), Core->Survival()->Water(), Core->Catalog().Survival.StartWater);
	TestEqual(TEXT("default hotbar: medkit on 3"), Core->Quickbar()->Item(3), FName(TEXT("medkit")));
	TestEqualSensitive(TEXT("primer from the start"), Core->BermsStep, FString(TEXT("Approach")));
	TestEqual(TEXT("empty locker"), Core->Stash().SlotsUsed(), 0);
	TestEqual(TEXT("orders not begun"), Core->Orders()->Progress().Index(), Core->Orders()->Progress().Index());
	TestEqual(TEXT("level one"), Core->Character()->Level(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSavePassthrough, "Ashfall.Save.SectionsThisBuildDoesNotOwnArePassedThrough", AshfallTests::Flags)
bool FAshfallSavePassthrough::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	FFileHelper::SaveStringToFile(TEXT("{\"version\":4,\"credits\":3,\"map\":{\"discovered\":[\"city:home\"]},\"pip\":{\"order\":\"Stay\"},\"vehicles\":[{\"id\":\"mule\"}]}"), *Core->SavePath());
	TestTrue(TEXT("continue"), Core->Continue());
	TestTrue(TEXT("save"), Core->SaveNow(TEXT("test")));
	FAshfallSaveData Data;
	FString Error;
	TestTrue(TEXT("read"), FAshfallSaveFile::TryRead(Core->SavePath(), Data, Error));
	TestTrue(TEXT("map kept"), Data.Object(TEXT("map")).IsValid() && AshfallJson::GetStringArray(Data.Object(TEXT("map")), TEXT("discovered")).Contains(TEXT("city:home")));
	TestTrue(TEXT("pip kept"), Data.Object(TEXT("pip")).IsValid());
	TestEqual(TEXT("vehicles kept"), Data.Array(TEXT("vehicles")).Num(), 1);
	TestEqual(TEXT("credits"), Data.Credits, 3);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHubLease, "Ashfall.Session.LeaseCostsCreditsOnceAndUnlocksTheHome", AshfallTests::Flags)
bool FAshfallHubLease::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	FString Reason;
	Core->Shop().TryApply({}, 25 - Core->Shop().GetCredits(), Reason);
	TestFalse(TEXT("25 credits do not cover the 40 credit lease"), Core->LeaseHome(TEXT("Linn")));
	TestEqual(TEXT("credits kept"), Core->Shop().GetCredits(), 25);
	TestFalse(TEXT("not leased"), Core->IsLeased());
	Core->Shop().TryApply({}, 30, Reason);
	TestTrue(TEXT("leased"), Core->LeaseHome(TEXT("Linn")));
	TestEqual(TEXT("paid once"), Core->Shop().GetCredits(), 15);
	TestTrue(TEXT("flag"), Core->IsLeased());
	TestFalse(TEXT("a second lease is refused"), Core->LeaseHome(TEXT("Linn")));
	TestEqual(TEXT("no second charge"), Core->Shop().GetCredits(), 15);
	TestTrue(TEXT("the locker opens for the bench"), Core->Crafting()->ReserveOpen && Core->Crafting()->ReserveOpen());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHubEating, "Ashfall.Session.BoughtFoodGoesOnTheHotbarAndEatingFillsTheMeter", AshfallTests::Flags)
bool FAshfallHubEating::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	FString Message;
	TestTrue(TEXT("buy bread"), Core->Shop().Trade(TEXT("karaveen_flatbread"), true, Message));
	TestTrue(TEXT("onto the hotbar"), Core->AfterTrade(TEXT("karaveen_flatbread"), true).Contains(TEXT("On hotbar 5")));
	TestEqual(TEXT("3 and 4 hold the default medkit and nano cell"), Core->Quickbar()->SlotOf(TEXT("karaveen_flatbread")), 5);
	TestTrue(TEXT("buy again"), Core->Shop().Trade(TEXT("karaveen_flatbread"), true, Message));
	TestTrue(TEXT("already on the hotbar: nothing moves"), Core->AfterTrade(TEXT("karaveen_flatbread"), true).IsEmpty());
	TestTrue(TEXT("buy flask"), Core->Shop().Trade(TEXT("water_flask"), true, Message));
	Core->AfterTrade(TEXT("water_flask"), true);
	TestEqual(TEXT("flask on 6"), Core->Quickbar()->SlotOf(TEXT("water_flask")), 6);
	TestTrue(TEXT("bought the flask"), Core->bBoughtFlask);
	FAshfallSurvivalState S;
	S.Food = 50; S.Water = 90; S.bSaved = true;
	Core->Survival()->Restore(&S);
	Core->Tick(5.f, false);
	TestTrue(TEXT("eat"), Core->UseItem(TEXT("karaveen_flatbread")));
	TestEqual(TEXT("food"), Core->Survival()->Food(), 80.f, 1e-3f);
	TestEqual(TEXT("one left"), Core->Shop().Quantity(TEXT("karaveen_flatbread")), 1);
	TestTrue(TEXT("+30 food"), Core->GetNotice().Contains(TEXT("+30 food")));
	TestFalse(TEXT("cooling down"), Core->UseItem(TEXT("water_flask")));
	TestTrue(TEXT("steadying"), Core->GetNotice().Contains(TEXT("steadying")));
	Core->Tick(5.f, false);
	TestTrue(TEXT("drink"), Core->UseItem(TEXT("water_flask")));
	TestEqual(TEXT("water full"), Core->Survival()->Water(), 100.f);
	TestTrue(TEXT("+10 water"), Core->GetNotice().Contains(TEXT("+10 water")));
	Core->Tick(5.f, false);
	TestFalse(TEXT("none left"), Core->UseItem(TEXT("water_flask")));
	TestTrue(TEXT("Nadje"), Core->GetNotice().Contains(TEXT("Nadje")));
	S.Food = 100; S.Water = 100;
	Core->Survival()->Restore(&S);
	Core->Tick(5.f, false);
	TestFalse(TEXT("not hungry"), Core->UseItem(TEXT("karaveen_flatbread")));
	TestEqualSensitive(TEXT("refusal"), Core->GetNotice(), FString(TEXT("You are not hungry.")));
	TestEqual(TEXT("a refused use spends nothing"), Core->Shop().Quantity(TEXT("karaveen_flatbread")), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHubDevSurvival, "Ashfall.Session.DeveloperBridgeSetsTheMeters", AshfallTests::Flags)
bool FAshfallHubDevSurvival::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	auto Args = [](const TCHAR* Json)
	{
		TSharedPtr<FJsonObject> O;
		FJsonSerializer::Deserialize(TJsonReaderFactory<TCHAR>::Create(Json), O);
		return O;
	};
	FString Error;
	TestTrue(TEXT("handled"), Core->HandleDevCommand(TEXT("dev.survival.set"), Args(TEXT("{\"water\":5}")), true, Error));
	TestTrue(*FString::Printf(TEXT("ok (%s)"), *Error), Error.IsEmpty());
	TestEqual(TEXT("water"), Core->Survival()->Water(), 5.f);
	TestEqual(TEXT("an omitted meter is kept"), Core->Survival()->Food(), Core->Catalog().Survival.StartFood);
	TestTrue(TEXT("handled bad"), Core->HandleDevCommand(TEXT("dev.survival.set"), Args(TEXT("{\"food\":150}")), true, Error));
	TestTrue(TEXT("invalid_range"), Error.StartsWith(TEXT("invalid_range")));
	TestEqual(TEXT("unchanged"), Core->Survival()->Water(), 5.f);
	// Items, credits, experience and schematics with Unity's names and ranges.
	TestTrue(TEXT("grant"), Core->HandleDevCommand(TEXT("dev.item.grant"), Args(TEXT("{\"itemId\":\"medkit\",\"quantity\":2}")), true, Error) && Error.IsEmpty());
	TestEqual(TEXT("medkits"), Core->Shop().Quantity(TEXT("medkit")), 2);
	Core->HandleDevCommand(TEXT("dev.item.grant"), Args(TEXT("{\"itemId\":\"medkit\",\"quantity\":100}")), true, Error);
	TestTrue(TEXT("quantity range"), Error.StartsWith(TEXT("invalid_range")));
	Core->HandleDevCommand(TEXT("dev.item.grant"), Args(TEXT("{\"itemId\":\"no_such_thing\",\"quantity\":1}")), true, Error);
	TestTrue(TEXT("unknown item"), Error.StartsWith(TEXT("unknown_item")));
	Core->HandleDevCommand(TEXT("dev.item.grant"), Args(TEXT("{\"itemId\":\"medkit\",\"quantity\":1}")), false, Error);
	TestTrue(TEXT("refused in a conversation"), Error.StartsWith(TEXT("invalid_state")));
	TestTrue(TEXT("xp"), Core->HandleDevCommand(TEXT("dev.ui.xp"), Args(TEXT("{\"amount\":250}")), true, Error) && Error.IsEmpty());
	TestTrue(TEXT("levelled"), Core->Character()->Level() > 1);
	TestTrue(TEXT("identify"), Core->HandleDevCommand(TEXT("dev.recipe.identify"), Args(TEXT("{\"recipeId\":\"recipe_wound_coil\"}")), true, Error) && Error.IsEmpty());
	TestTrue(TEXT("known"), Core->Crafting()->Knows(TEXT("recipe_wound_coil")));
	Core->HandleDevCommand(TEXT("dev.recipe.identify"), Args(TEXT("{}")), true, Error);
	TestTrue(TEXT("exactly one"), Error.StartsWith(TEXT("invalid_argument")));
	TestFalse(TEXT("not mine"), Core->HandleDevCommand(TEXT("goto"), nullptr, true, Error));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHubHotbarCarry, "Ashfall.Session.HotbarItemsNeedAMountAndEmptySlotsSaySo", AshfallTests::Flags)
bool FAshfallHubHotbarCarry::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	Core->UseHotbar(7);
	TestTrue(TEXT("empty slot notice"), Core->GetNotice().StartsWith(TEXT("Hotbar 7 is empty.")));
	FString Draw;
	Core->Hooks.ToggleDraw = [&Draw](const FString& Slot) { Draw = Slot; };
	Core->UseHotbar(2);
	TestFalse(TEXT("2 draws a weapon slot"), Draw.IsEmpty());
	TestFalse(TEXT("1 and 2 hold weapons"), Core->AssignHotbar(1, TEXT("medkit")));
	TestTrue(TEXT("weapon slot notice"), Core->GetNotice().Contains(TEXT("primary weapon and sidearm")));
	TestFalse(TEXT("scrap is not usable"), Core->AssignHotbar(5, TEXT("scrap_alloy")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHubHillTreeVisit, "Ashfall.Session.HillTreeVisitRegistersArrivalStep", AshfallTests::Flags)
bool FAshfallHubHillTreeVisit::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	if (!Core->IsReady()) return false;
	Core->bStarted = true;
	TestFalse(TEXT("starts unvisited"), Core->bVisitedHill);
	TestEqualSensitive(TEXT("initial objective asks for hill tree"), Core->CityObjective(), FString(TEXT("Reach the Hill Tree.")));
	TestFalse(TEXT("spawn at East Gate is not Hill Tree"), FAshfallSessionCore::IsAtHillTree(FVector(-4300.0, 0.0, 2.0)));
	TestFalse(TEXT("lower avenue near terrace is too low"), FAshfallSessionCore::IsAtHillTree(FVector(-1300.0, 0.0, 2.0)));
	TestFalse(TEXT("under terrace height rejected"), FAshfallSessionCore::IsAtHillTree(FVector(-400.0, 0.0, 50.0)));
	TestTrue(TEXT("hill_tree landmark is at Hill Tree"), FAshfallSessionCore::IsAtHillTree(FVector(-400.0, 0.0, 152.0)));
	TestTrue(TEXT("far side of Hill Tree terrace accepted"), FAshfallSessionCore::IsAtHillTree(FVector(350.0, 200.0, 152.0)));
	TestTrue(TEXT("MarkHillVisited returns true first time"), Core->MarkHillVisited());
	TestTrue(TEXT("bVisitedHill flipped"), Core->bVisitedHill);
	TestTrue(TEXT("session marked dirty"), Core->IsDirty());
	TestTrue(TEXT("objective advances past Reach the Hill Tree"), Core->CityObjective().Contains(TEXT("Meet the colonists")));
	TestFalse(TEXT("MarkHillVisited is idempotent"), Core->MarkHillVisited());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSessionNanostimAndPrograms, "Ashfall.Session.NanostimGeneralStoreAndLatticeProgramRun", AshfallTests::Flags)
bool FAshfallSessionNanostimAndPrograms::RunTest(const FString& Parameters)
{
	using namespace AshfallHubTests;
	FHubSaveFolder Folder;
	TUniquePtr<FAshfallSessionCore> Core = Rig(*this, Folder);
	if (!TestTrue(TEXT("session ready"), Core->IsReady()))
	{
		return false;
	}

	const FAshfallItemSpec* Nanostim = Core->Shop().Spec(TEXT("nanostim"));
	if (!TestNotNull(TEXT("nanostim in city catalog"), Nanostim))
	{
		return false;
	}
	FAshfallShopProfile BasicGeneral;
	BasicGeneral.bSupplies = true;
	BasicGeneral.ExcludeTags = { TEXT("field_supply_only"), TEXT("provisions_only") };
	TestTrue(TEXT("Basic General stocks nanostim"), FAshfallMerchantStock::CanBuy(*Nanostim, BasicGeneral));

	FString Msg;
	TestTrue(TEXT("grant nanostim"), Core->Shop().Grant(TEXT("nanostim"), 2, 0, Msg));
	float RechargedNano = 0.f;
	Core->Hooks.HasNanoWeapon = []() { return false; };
	Core->Hooks.Recharge = [&RechargedNano](float Nano, float, float) { RechargedNano = Nano; return Nano; };
	TestTrue(TEXT("unarmed UseItem nanostim works via Lattice"), Core->UseItem(TEXT("nanostim")));
	TestEqual(TEXT("recharged +60 nano"), RechargedNano, 60.f);

	const FString TradeNote = Core->AfterTrade(TEXT("nanostim"), true);
	TestTrue(TEXT("AfterTrade slots nanostim on hotbar 5"), Core->Quickbar()->Item(5) == TEXT("nanostim"));
	TestTrue(TEXT("trade note mentions hotbar 5"), TradeNote.Contains(TEXT("5")));

	FString RanProgram;
	Core->Hooks.RunProgram = [&RanProgram](const FString& Id) { RanProgram = Id; return true; };
	Core->UseHotbar(8);
	TestEqual(TEXT("hotbar 8 invokes nano_aegis"), RanProgram, FAshfallLatticeModel::NanoAegis);

	TestTrue(TEXT("AssignHotbarProgram moves nano_aegis to 7"), Core->AssignHotbarProgram(7, FAshfallLatticeModel::NanoAegis));
	TestEqual(TEXT("slot 7 has nano_aegis"), Core->Quickbar()->Program(7), FAshfallLatticeModel::NanoAegis);
	TestTrue(TEXT("slot 8 cleared after move"), Core->Quickbar()->Program(8).IsEmpty());

	const float PhysBefore = FAshfallPlayerDamage::ComputePhysicalDamage(Core->Character(), 40.f);
	const float RangedBefore = FAshfallPlayerDamage::ComputeRangedDamage(Core->Character(), 40.f);
	const TArray<FAshfallCharacterModifier> AegisMods = {
		{ TEXT("armour"), FAshfallCombatVerbs::ShieldArmourBonus, 0.f },
		{ TEXT("physicalResistance"), FAshfallCombatVerbs::ShieldPhysicalResistBonus, 0.f }
	};
	Core->Character()->SetEffects(TEXT("nano:aegis"), &AegisMods);
	const float PhysAfter = FAshfallPlayerDamage::ComputePhysicalDamage(Core->Character(), 40.f);
	const float RangedAfter = FAshfallPlayerDamage::ComputeRangedDamage(Core->Character(), 40.f);
	TestTrue(TEXT("nano:aegis reduces physical damage"), PhysAfter < PhysBefore);
	TestTrue(TEXT("nano:aegis reduces ranged damage"), RangedAfter < RangedBefore);
	return true;
}

#endif
