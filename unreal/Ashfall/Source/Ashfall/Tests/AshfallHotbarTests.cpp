// Ports of the pure hotbar cases of Unity HomeJournalHotbarTests.cs and LoadoutFixTests.cs, and the model half of
// PlaytestUiTests.LocksRoundTripThroughTheSaveAndDropUnknownIds (ItemLocks; the save rig belongs to the session port).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallItemLocks.h"

namespace AshfallHotbarTests
{
	inline FName N(const TCHAR* Id) { return FName(Id); }

	inline TFunction<bool(FName)> Only(TArray<FName> Ids)
	{
		return [Ids](FName Id) { return Ids.Contains(Id); };
	}

	inline FAshfallHotbarEntry Entry(int32 Slot, const TCHAR* ItemId)
	{
		FAshfallHotbarEntry E;
		E.Slot = Slot;
		E.ItemId = FName(ItemId);
		return E;
	}
}

using namespace AshfallHotbarTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHotbarWeaponsAndMoves, "Ashfall.Hotbar.HotbarKeepsWeaponsOnOneAndTwoAndMovesItemsBetweenSlots", AshfallTests::Flags)
bool FAshfallHotbarWeaponsAndMoves::RunTest(const FString& Parameters)
{
	FAshfallHotbarModel Bar(Only({ N(TEXT("medkit")), N(TEXT("nano_cell")), N(TEXT("trauma_kit")) }));
	TestEqual(TEXT("3"), Bar.Item(3), N(TEXT("medkit")));
	TestEqual(TEXT("4"), Bar.Item(4), N(TEXT("nano_cell")));
	TestEqual(TEXT("weapon 1"), FAshfallHotbarModel::WeaponSlot(1), FString(TEXT("primary")));
	TestEqual(TEXT("weapon 2"), FAshfallHotbarModel::WeaponSlot(2), FString(TEXT("secondary")));
	TestEqual(TEXT("key 10"), FAshfallHotbarModel::Key(10), FString(TEXT("0")));
	FString Reason;
	TestFalse(TEXT("weapon slot"), Bar.Assign(1, N(TEXT("medkit")), Reason));
	TestEqual(TEXT("weapon_slot"), Reason, FString(TEXT("weapon_slot")));
	TestFalse(TEXT("salvage"), Bar.Assign(5, N(TEXT("scrap_coil")), Reason));
	TestEqual(TEXT("not_usable"), Reason, FString(TEXT("not_usable")));
	TestTrue(*Reason, Bar.Assign(10, N(TEXT("medkit")), Reason));
	TestEqual(TEXT("10"), Bar.Item(10), N(TEXT("medkit")));
	TestTrue(TEXT("assigning again moves the item"), Bar.Item(3).IsNone());
	TestTrue(TEXT("swap"), Bar.Swap(4, 10));
	TestEqual(TEXT("4 medkit"), Bar.Item(4), N(TEXT("medkit")));
	TestEqual(TEXT("10 cell"), Bar.Item(10), N(TEXT("nano_cell")));
	TestTrue(TEXT("clear"), Bar.Clear(10));
	TestFalse(TEXT("clear again"), Bar.Clear(10));
	const TArray<FAshfallHotbarEntry> Saved = Bar.Capture();
	FAshfallHotbarModel Other(Only({ N(TEXT("medkit")), N(TEXT("nano_cell")) }));
	Other.Restore(&Saved);
	TestEqual(TEXT("restored 4"), Other.Item(4), N(TEXT("medkit")));
	TestTrue(TEXT("restored 3 empty"), Other.Item(3).IsNone());
	TestTrue(TEXT("restored 10 empty"), Other.Item(10).IsNone());
	Other.Restore(nullptr);
	TestEqual(TEXT("a save from before the hotbar gets the defaults"), Other.Item(3), N(TEXT("medkit")));
	const TArray<FAshfallHotbarEntry> Empty;
	Other.Restore(&Empty);
	bool bAllEmpty = true;
	for (int32 I = 1; I <= 10; ++I)
	{
		bAllEmpty &= Other.Item(I).IsNone();
	}
	TestTrue(TEXT("an empty saved bar stays empty"), bAllEmpty);
	const TArray<FAshfallHotbarEntry> Mixed = { Entry(2, TEXT("medkit")), Entry(5, TEXT("medkit")), Entry(6, TEXT("medkit")), Entry(7, TEXT("scrap_coil")) };
	Other.Restore(&Mixed);
	TestEqual(TEXT("5"), Other.Item(5), N(TEXT("medkit")));
	TestTrue(TEXT("one slot per item"), Other.Item(6).IsNone());
	TestTrue(TEXT("7 unusable"), Other.Item(7).IsNone());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHotbarCellsMoveAndSwap, "Ashfall.Hotbar.HotbarCellsMoveAndSwapButOneAndTwoStayFixed", AshfallTests::Flags)
bool FAshfallHotbarCellsMoveAndSwap::RunTest(const FString& Parameters)
{
	FAshfallHotbarModel Bar(Only({ N(TEXT("medkit")), N(TEXT("nano_cell")), N(TEXT("trauma_kit")) }));
	TestTrue(TEXT("a cell dragged onto an empty cell moves"), Bar.Swap(3, 5));
	TestTrue(TEXT("3 empty"), Bar.Item(3).IsNone());
	TestEqual(TEXT("5"), Bar.Item(5), N(TEXT("medkit")));
	TestTrue(TEXT("onto a full cell swaps"), Bar.Swap(4, 5));
	TestEqual(TEXT("5 cell"), Bar.Item(5), N(TEXT("nano_cell")));
	TestEqual(TEXT("4 medkit"), Bar.Item(4), N(TEXT("medkit")));
	TestFalse(TEXT("4 onto 1"), Bar.Swap(4, 1));
	TestFalse(TEXT("1 and 2 hold the weapons"), Bar.Swap(2, 7));
	FAshfallHotbarModel Restored(Only({ N(TEXT("medkit")), N(TEXT("nano_cell")) }));
	const TArray<FAshfallHotbarEntry> Saved = Bar.Capture();
	Restored.Restore(&Saved);
	TestEqual(TEXT("4"), Restored.Item(4), N(TEXT("medkit")));
	TestEqual(TEXT("5"), Restored.Item(5), N(TEXT("nano_cell")));
	TestTrue(TEXT("the order survives the save"), Restored.Item(3).IsNone());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallHotbarEntryJson, "Ashfall.Hotbar.EntriesRoundTripThroughJson", AshfallTests::Flags)
bool FAshfallHotbarEntryJson::RunTest(const FString& Parameters)
{
	FAshfallHotbarEntry Program;
	Program.Slot = 6;
	Program.Kind = EAshfallHotbarBindingKind::Program;
	Program.ProgramId = TEXT("emp_pulse");
	const FAshfallHotbarEntry Back = FAshfallHotbarEntry::FromJson(Program.ToJson());
	TestEqual(TEXT("slot"), Back.Slot, 6);
	TestTrue(TEXT("kind"), Back.Kind == EAshfallHotbarBindingKind::Program);
	TestEqual(TEXT("program"), Back.ProgramId, FString(TEXT("emp_pulse")));
	// a v4 save writes the kind as a JsonUtility number, or leaves it out (Item)
	TSharedRef<FJsonObject> Unity = MakeShared<FJsonObject>();
	Unity->SetNumberField(TEXT("slot"), 5);
	Unity->SetStringField(TEXT("itemId"), TEXT("medkit"));
	const FAshfallHotbarEntry Item = FAshfallHotbarEntry::FromJson(Unity);
	TestTrue(TEXT("item kind"), Item.Kind == EAshfallHotbarBindingKind::Item);
	TestEqual(TEXT("item"), Item.ItemId, N(TEXT("medkit")));
	Unity->SetNumberField(TEXT("kind"), 1);
	TestTrue(TEXT("numeric program kind"), FAshfallHotbarEntry::FromJson(Unity).Kind == EAshfallHotbarBindingKind::Program);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallItemLocksRoundTrip, "Ashfall.ItemLocks.LocksRoundTripThroughTheSaveAndDropUnknownIds", AshfallTests::Flags)
bool FAshfallItemLocksRoundTrip::RunTest(const FString& Parameters)
{
	FAshfallItemLocks Locks;
	int32 Changes = 0;
	Locks.Changed.AddLambda([&Changes]() { ++Changes; });
	TestTrue(TEXT("toggle on"), Locks.Toggle(N(TEXT("medkit"))));
	TestFalse(TEXT("toggle off"), Locks.Toggle(N(TEXT("medkit"))));
	TestTrue(TEXT("set"), Locks.Set(N(TEXT("medkit")), true));
	TestFalse(TEXT("no change, no event"), Locks.Set(N(TEXT("medkit")), true));
	TestEqual(TEXT("changes"), Changes, 3);
	TestFalse(TEXT("toggle null"), Locks.Toggle(NAME_None));
	TestFalse(TEXT("empty id"), Locks.IsLocked(NAME_None));
	// the save part: ToggleLock both kinds, capture, add a kind a later catalogue dropped, restore with the catalogue's ids
	Locks.Set(N(TEXT("scrap_alloy")), true);
	const TArray<FName> Saved = Locks.Capture();
	TestEqual(TEXT("captured in order"), Saved, TArray<FName>({ N(TEXT("medkit")), N(TEXT("scrap_alloy")) }));
	TArray<FName> Back = Saved;
	Back.Add(N(TEXT("no_such_item")));
	FAshfallItemLocks Other;
	const TArray<FName> Skipped = Other.Restore(Back, [](FName Id) { return Id != FName(TEXT("no_such_item")); });
	TestTrue(TEXT("both locked"), Other.IsLocked(N(TEXT("medkit"))) && Other.IsLocked(N(TEXT("scrap_alloy"))));
	TestEqual(TEXT("count"), Other.Count(), 2);
	TestTrue(TEXT("skipped"), Skipped.Contains(N(TEXT("no_such_item"))));
	FAshfallItemLocks Third;
	Third.Restore({}, nullptr);
	TestEqual(TEXT("an older save without the field loads with nothing locked"), Third.Count(), 0);
	return true;
}

#endif
