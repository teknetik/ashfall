// Ports of Unity Tests/Editor/LootTests.cs (Ashfall.Loot.*), against ward_crafting.json and city_catalog.json.
// Not ported: KillIsOnlyPaidAfterThePayoutSucceeds (Health/FeralDroid/LootSource components); the prefab halves of
// DepotForemanIsATougherUniformlyScaledWorkerVariant and SalvagePrefabsAreWiredForInteraction (prefab assets; their loot-table
// references are checked here).
#include "Tests/AshfallCraftingTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallLootBook.h"

using namespace AshfallCraftingTests;

namespace AshfallLootTests
{
	static const FAshfallLootTable& Table(const TCHAR* Id) { return *Shipped().FindLootTable(Id); }

	static TMap<FName, int32> AsMap(const TArray<FAshfallItemStack>& Stacks)
	{
		TMap<FName, int32> Result;
		for (const FAshfallItemStack& S : Stacks) Result.Add(S.ItemId, S.Quantity);
		return Result;
	}

	static bool Contains(const TArray<FAshfallItemStack>& Stacks, const TCHAR* Id)
	{
		return Stacks.ContainsByPredicate([Id](const FAshfallItemStack& S) { return S.ItemId == FName(Id); });
	}
}

using namespace AshfallLootTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootSplitMixGeneratorMatchesReferenceVectors, "Ashfall.Loot.SplitMixGeneratorMatchesReferenceVectors", AshfallTests::Flags)
bool FAshfallLootSplitMixGeneratorMatchesReferenceVectors::RunTest(const FString& Parameters)
{
	FAshfallLootRng Rng(1729);
	TestTrue(TEXT("first"), Rng.NextULong() == 0xc027d2a98bba7194ULL);
	TestTrue(TEXT("second"), Rng.NextULong() == 0x4e4d58faa87007d9ULL);
	TestTrue(TEXT("third"), Rng.NextULong() == 0x95cc471323c889a6ULL);
	Rng = FAshfallLootRng(1729);
	TestEqual(TEXT("double 1"), Rng.NextDouble(), 0.7506076492243012, 1e-15);
	TestEqual(TEXT("double 2"), Rng.NextDouble(), 0.30586773032740666, 1e-15);
	uint64 State = 0;
	TestTrue(TEXT("save/parse"), FAshfallLootRng::TryParse(FAshfallLootRng(99).Save(), State) && State == 99);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootSeededDroneRollsAreExact, "Ashfall.Loot.SeededDroneRollsAreExactAndBadLuckProtectionFires", AshfallTests::Flags)
bool FAshfallLootSeededDroneRollsAreExact::RunTest(const FString& Parameters)
{
	FAshfallLootBook Book(1729);
	FAshfallLootTable T;
	T.Id = TEXT("loot_feral_scrap_drone");
	T.Entries = {
		FAshfallLootEntry(N(TEXT("scrap_alloy")), 1, 2, 1.f, 0),
		FAshfallLootEntry(N(TEXT("nanite_residue")), 2, 3, 1.f, 0),
		FAshfallLootEntry(N(TEXT("copper_filament")), 1, 1, .6f, 2),
		FAshfallLootEntry(N(TEXT("micro_capacitor")), 1, 1, .45f, 2),
		FAshfallLootEntry(N(TEXT("optic_lens_cracked")), 1, 1, .3f, 3)
	};
	TestTrue(TEXT("roll 1"), SameMap(AsMap(Book.Roll(T)), TMap<FName, int32>({ { N(TEXT("scrap_alloy")), 1 }, { N(TEXT("nanite_residue")), 3 }, { N(TEXT("copper_filament")), 1 } })));
	TestEqual(TEXT("capacitor missed"), Book.Misses(T.Id, N(TEXT("micro_capacitor"))), 1);
	TestEqual(TEXT("lens missed"), Book.Misses(T.Id, N(TEXT("optic_lens_cracked"))), 1);
	TestTrue(TEXT("roll 2"), SameMap(AsMap(Book.Roll(T)), TMap<FName, int32>({ { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 3 }, { N(TEXT("copper_filament")), 1 }, { N(TEXT("optic_lens_cracked")), 1 } })));
	TestEqual(TEXT("capacitor 2"), Book.Misses(T.Id, N(TEXT("micro_capacitor"))), 2);
	TestEqual(TEXT("lens 0"), Book.Misses(T.Id, N(TEXT("optic_lens_cracked"))), 0);
	TestTrue(TEXT("roll 3 pity"), SameMap(AsMap(Book.Roll(T)), TMap<FName, int32>({ { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 3 }, { N(TEXT("copper_filament")), 1 }, { N(TEXT("micro_capacitor")), 1 } })));
	TestEqual(TEXT("capacitor 0"), Book.Misses(T.Id, N(TEXT("micro_capacitor"))), 0);
	TestEqualSensitive(TEXT("generator state"), Book.GetRng().Save(), FString(TEXT("454021de755d4bfc")));

	const FAshfallLootTable& ShippedDrone = Table(TEXT("loot_feral_scrap_drone"));
	TestTrue(TEXT("shipped table carries nano substrate"), ShippedDrone.Entries.ContainsByPredicate([](const FAshfallLootEntry& E) { return E.ItemId == N(TEXT("nano_substrate")); }));
	TestTrue(TEXT("shipped table carries implant parts"), ShippedDrone.Entries.ContainsByPredicate([](const FAshfallLootEntry& E) { return E.ItemId == N(TEXT("shell_wrist_mk1")); }));
	FAshfallLootBook A(1729), B(1729);
	for (int32 RollIdx = 0; RollIdx < 4; ++RollIdx)
	{
		TestTrue(TEXT("shipped drone deterministic"), SameMap(AsMap(A.Roll(ShippedDrone)), AsMap(B.Roll(ShippedDrone))));
		TestTrue(TEXT("pity bounds capacitor misses"), A.Misses(ShippedDrone.Id, N(TEXT("micro_capacitor"))) <= 2);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootPityThresholdBoundsConsecutiveMisses, "Ashfall.Loot.PityThresholdBoundsConsecutiveMisses", AshfallTests::Flags)
bool FAshfallLootPityThresholdBoundsConsecutiveMisses::RunTest(const FString& Parameters)
{
	FAshfallLootTable T;
	T.Id = TEXT("t");
	T.Entries = { FAshfallLootEntry(N(TEXT("rare")), 1, 1, 1e-9f, 3) };
	FAshfallLootBook Book(7);
	TArray<int32> Pattern;
	for (int32 Index = 0; Index < 12; ++Index) Pattern.Add(Book.Roll(T).Num());
	TestEqual(TEXT("pattern"), Pattern, TArray<int32>({ 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1 }));
	FAshfallLootTable Plain;
	Plain.Id = TEXT("u");
	Plain.Entries = { FAshfallLootEntry(N(TEXT("rare")), 1, 1, 1e-9f) };
	int32 Sum = 0;
	for (int32 Index = 0; Index < 50; ++Index) Sum += Book.Roll(Plain).Num();
	TestEqual(TEXT("never without protection"), Sum, 0);
	TestEqual(TEXT("50 misses"), Book.Misses(TEXT("u"), N(TEXT("rare"))), 50);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootRealTablesNeverExceedTheirPityWindow, "Ashfall.Loot.RealTablesNeverExceedTheirPityWindow", AshfallTests::Flags)
bool FAshfallLootRealTablesNeverExceedTheirPityWindow::RunTest(const FString& Parameters)
{
	for (const FAshfallLootTable& T : Shipped().LootTables)
	{
		FAshfallLootBook Book(4242);
		TMap<FName, int32> Run;
		for (const FAshfallLootEntry& E : T.Entries) Run.Add(E.ItemId, 0);
		bool bOk = true;
		for (int32 Index = 0; Index < 400; ++Index)
		{
			const TArray<FAshfallItemStack> Got = Book.Roll(T);
			for (const FAshfallLootEntry& E : T.Entries)
			{
				if (Got.ContainsByPredicate([&E](const FAshfallItemStack& S) { return S.ItemId == E.ItemId; })) Run[E.ItemId] = 0;
				else Run[E.ItemId]++;
				if (E.PityAfter > 0 && Run[E.ItemId] > E.PityAfter) bOk = false;
			}
		}
		TestTrue(*T.Id, bOk);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootForemanCoreIsGuaranteedUntilCollected, "Ashfall.Loot.ForemanCoreIsGuaranteedUntilCollectedThenNeverDrops", AshfallTests::Flags)
bool FAshfallLootForemanCoreIsGuaranteedUntilCollected::RunTest(const FString& Parameters)
{
	const FAshfallLootTable& T = Table(TEXT("loot_depot_foreman"));
	FAshfallLootBook Book(1);
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const TMap<FName, int32> Drop = AsMap(Book.Roll(T));
		TestEqual(TEXT("core"), Drop.FindRef(N(TEXT("foreman_control_core"))), 1);
		const int32 Actuators = Drop.FindRef(N(TEXT("actuator_intact")));
		TestTrue(TEXT("actuators 1..2"), Actuators >= 1 && Actuators <= 2);
	}
	Book.MarkCollected(N(TEXT("foreman_control_core")));
	bool bAny = false;
	for (int32 Index = 0; Index < 40; ++Index) bAny |= Contains(Book.Roll(T), TEXT("foreman_control_core"));
	TestFalse(TEXT("never again"), bAny);
	int32 MissesInARow = 0;
	bool bOk = true;
	for (int32 Index = 0; Index < 200; ++Index)
	{
		if (Contains(Book.Roll(T), TEXT("lattice_shard"))) MissesInARow = 0;
		else if (++MissesInARow > 1) bOk = false;
	}
	TestTrue(TEXT("never two shard misses in a row"), bOk);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootQuantityRangesAreInclusive, "Ashfall.Loot.QuantityRangesAreInclusiveAndMergeDuplicates", AshfallTests::Flags)
bool FAshfallLootQuantityRangesAreInclusive::RunTest(const FString& Parameters)
{
	FAshfallLootTable T;
	T.Id = TEXT("q");
	T.Entries = { FAshfallLootEntry(N(TEXT("a")), 2, 4, 1), FAshfallLootEntry(N(TEXT("a")), 1, 1, 1), FAshfallLootEntry(N(TEXT("b")), 3, 1, 1) };
	FAshfallLootBook Book(11);
	TSet<int32> Seen;
	bool bOk = true;
	for (int32 Index = 0; Index < 200; ++Index)
	{
		const TMap<FName, int32> Drop = AsMap(Book.Roll(T));
		const int32 A = Drop.FindRef(N(TEXT("a")));
		bOk &= Drop.Num() == 2 && Drop.FindRef(N(TEXT("b"))) == 3 && A >= 3 && A <= 5;
		Seen.Add(A);
	}
	TestTrue(TEXT("every drop in range"), bOk);
	TestTrue(TEXT("3, 4 and 5 seen"), Seen.Num() == 3 && Seen.Contains(3) && Seen.Contains(4) && Seen.Contains(5));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootStateRoundTrips, "Ashfall.Loot.LootStateRoundTripsAndContinuesTheSameSequence", AshfallTests::Flags)
bool FAshfallLootStateRoundTrips::RunTest(const FString& Parameters)
{
	const FAshfallLootTable& T = Table(TEXT("loot_scrap_heap"));
	FAshfallLootBook A(1729);
	for (int32 Index = 0; Index < 7; ++Index) A.Roll(T);
	A.MarkCollected(N(TEXT("lattice_shard")));
	const FAshfallLootState Saved = FAshfallLootState::FromJson(A.Capture().ToJson());
	FAshfallLootBook B(5);
	TestTrue(TEXT("restored"), B.Restore(&Saved));
	TestTrue(TEXT("collected"), B.HasCollected(N(TEXT("lattice_shard"))));
	TestEqual(TEXT("rolls"), B.Rolls(), 7);
	for (const FAshfallLootEntry& E : T.Entries) TestEqual(*E.ItemId.ToString(), B.Misses(T.Id, E.ItemId), A.Misses(T.Id, E.ItemId));
	bool bSame = true;
	for (int32 Index = 0; Index < 25; ++Index) bSame &= SameMap(AsMap(B.Roll(T)), AsMap(A.Roll(T)));
	TestTrue(TEXT("same sequence"), bSame);
	FAshfallLootState Bad;
	Bad.Rng = TEXT("not hex");
	TestFalse(TEXT("bad rng"), B.Restore(&Bad));
	TestFalse(TEXT("null"), B.Restore(nullptr));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootCacheCollectsWhatFits, "Ashfall.Loot.CacheCollectsWhatFitsAndKeepsTheRest", AshfallTests::Flags)
bool FAshfallLootCacheCollectsWhatFits::RunTest(const FString& Parameters)
{
	TUniquePtr<FAshfallShopModel> Pack = NewPack(City().Items);
	Give(*this, *Pack, { { N(TEXT("scrap_alloy")), 29 } });
	FAshfallSalvageContents Cache({ { N(TEXT("scrap_alloy")), 3 }, { N(TEXT("nanite_residue")), 2 }, { N(TEXT("lattice_shard")), 1 }, { N(TEXT("scrap_alloy")), 1 }, { N(TEXT("not_an_item")), 1 } });
	TestEqual(TEXT("merged"), Cache.Quantity(N(TEXT("scrap_alloy"))), 4);
	TestEqual(TEXT("rare glow"), int32(Cache.BestRarity(*Pack)), int32(EAshfallItemRarity::Rare));
	TArray<FAshfallItemStack> Taken, Left;
	TestTrue(TEXT("collect"), Cache.Collect(*Pack, Taken, Left));
	TestTrue(TEXT("taken"), SameMap(AsMap(Taken), TMap<FName, int32>({ { N(TEXT("scrap_alloy")), 1 }, { N(TEXT("nanite_residue")), 2 }, { N(TEXT("lattice_shard")), 1 } })));
	TestTrue(TEXT("left"), SameMap(AsMap(Left), TMap<FName, int32>({ { N(TEXT("scrap_alloy")), 3 }, { N(TEXT("not_an_item")), 1 } })));
	TestEqual(TEXT("alloy 30"), Pack->Quantity(N(TEXT("scrap_alloy"))), 30);
	TestEqual(TEXT("shard"), Pack->Quantity(N(TEXT("lattice_shard"))), 1);
	TestEqual(TEXT("common glow"), int32(Cache.BestRarity(*Pack)), int32(EAshfallItemRarity::Common));
	TestFalse(TEXT("still full"), Cache.Collect(*Pack, Taken, Left));
	TestEqual(TEXT("nothing taken"), Taken.Num(), 0);
	TestEqual(TEXT("alloy left"), AsMap(Left).FindRef(N(TEXT("scrap_alloy"))), 3);
	FString R;
	TestTrue(TEXT("sell"), Pack->Sell(N(TEXT("scrap_alloy")), 10, R));
	TestTrue(TEXT("collect again"), Cache.Collect(*Pack, Taken, Left));
	TestEqual(TEXT("3 alloy"), AsMap(Taken).FindRef(N(TEXT("scrap_alloy"))), 3);
	TestTrue(TEXT("only unknown left"), Cache.Stacks().Num() == 1 && Cache.Stacks()[0].ItemId == N(TEXT("not_an_item")));
	TestTrue(TEXT("empty"), FAshfallSalvageContents({ { N(TEXT("scrap_alloy")), 0 }, { NAME_None, 1 } }).Empty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootCacheTakesPartialStacks, "Ashfall.Loot.CacheTakesPartialStacksWithinWeightCapacity", AshfallTests::Flags)
bool FAshfallLootCacheTakesPartialStacks::RunTest(const FString& Parameters)
{
	TArray<FAshfallItemSpec> Items = { AshfallTests::Item(TEXT("alloy"), TEXT("Alloy"), 0, 0), AshfallTests::Item(TEXT("wire"), TEXT("Wire"), 0, 0) };
	Items[0].WeightKg = 2;
	Items[1].WeightKg = 1;
	TUniquePtr<FAshfallShopModel> Pack = NewPack(Items);
	Pack->CapacityFailure = [](const TMap<FName, int32>& Future)
	{
		return Future.FindRef(FName(TEXT("alloy"))) * 2 + Future.FindRef(FName(TEXT("wire"))) > 5 ? FString(TEXT("over_capacity")) : FString();
	};
	FAshfallSalvageContents Cache({ { N(TEXT("alloy")), 3 }, { N(TEXT("wire")), 3 } });
	TArray<FAshfallItemStack> Taken, Left;
	TestTrue(TEXT("collect"), Cache.Collect(*Pack, Taken, Left));
	TestTrue(TEXT("taken"), SameMap(AsMap(Taken), TMap<FName, int32>({ { N(TEXT("alloy")), 2 }, { N(TEXT("wire")), 1 } })));
	TestTrue(TEXT("left"), SameMap(AsMap(Left), TMap<FName, int32>({ { N(TEXT("alloy")), 1 }, { N(TEXT("wire")), 2 } })));
	TestEqual(TEXT("weight 5"), Pack->PackWeightKg(), 5.f);
	FString R;
	TestFalse(TEXT("dry run refuses"), Pack->CanApply({ { N(TEXT("wire")), 1 } }, 0, R));
	TestEqual(TEXT("dry run commits nothing"), Pack->Quantity(N(TEXT("wire"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootHeapSearchCancelsCompletesAndRespawns, "Ashfall.Loot.HeapSearchCancelsCompletesAndRespawnsOnTheClock", AshfallTests::Flags)
bool FAshfallLootHeapSearchCancelsCompletesAndRespawns::RunTest(const FString& Parameters)
{
	FAshfallSalvageSearch S(1.2f, 270, .6f);
	auto Is = [this](const TCHAR* What, EAshfallSalvageTick Actual, EAshfallSalvageTick Expected) { TestEqual(What, int32(Actual), int32(Expected)); };
	TestEqual(TEXT("ready"), int32(S.State()), int32(EAshfallSalvageNodeState::Ready));
	TestTrue(TEXT("begin"), S.Begin(10, FVector::ZeroVector));
	TestFalse(TEXT("not twice"), S.Begin(10, FVector::ZeroVector));
	Is(TEXT("height and small steps"), S.Tick(10.5f, FVector(.3, 5, .3), true), EAshfallSalvageTick::None);
	TestEqual(TEXT("progress"), S.Progress(10.6f), .5f, 1e-4f);
	Is(TEXT("moved away"), S.Tick(10.7f, FVector(.7, 0, 0), true), EAshfallSalvageTick::Cancelled);
	TestEqual(TEXT("ready again"), int32(S.State()), int32(EAshfallSalvageNodeState::Ready));
	TestTrue(TEXT("begin 2"), S.Begin(20, FVector::ZeroVector));
	Is(TEXT("menu"), S.Tick(20.5f, FVector::ZeroVector, false), EAshfallSalvageTick::Cancelled);
	TestTrue(TEXT("begin 3"), S.Begin(30, FVector::OneVector));
	Is(TEXT("not yet"), S.Tick(31.1f, FVector::OneVector, true), EAshfallSalvageTick::None);
	Is(TEXT("done"), S.Tick(31.2f, FVector::OneVector, true), EAshfallSalvageTick::Completed);
	TestEqual(TEXT("depleted"), int32(S.State()), int32(EAshfallSalvageNodeState::Depleted));
	TestFalse(TEXT("depleted refuses"), S.Begin(40, FVector::OneVector));
	TestEqual(TEXT("respawn remaining"), S.RespawnRemaining(131.2f), 170.f, 1e-3f);
	Is(TEXT("not respawned"), S.Tick(301, FVector::OneVector, true), EAshfallSalvageTick::None);
	Is(TEXT("respawned"), S.Tick(301.2f, FVector::OneVector, true), EAshfallSalvageTick::Respawned);
	TestEqual(TEXT("ready at the end"), int32(S.State()), int32(EAshfallSalvageNodeState::Ready));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootDepotForemanTable, "Ashfall.Loot.DepotForemanIsATougherUniformlyScaledWorkerVariant", AshfallTests::Flags)
bool FAshfallLootDepotForemanTable::RunTest(const FString& Parameters)
{
	// The data half: the foreman prefab (scale, health, droid tuning, material) is a world asset.
	TestNotNull(TEXT("loot_depot_foreman"), Shipped().FindLootTable(TEXT("loot_depot_foreman")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLootSalvageHeapTable, "Ashfall.Loot.SalvagePrefabsAreWiredForInteraction", AshfallTests::Flags)
bool FAshfallLootSalvageHeapTable::RunTest(const FString& Parameters)
{
	// The data half: SalvageHeapNode's table (loot_scrap_heap) exists; the prefabs themselves are world assets.
	TestNotNull(TEXT("loot_scrap_heap"), Shipped().FindLootTable(TEXT("loot_scrap_heap")));
	return true;
}

#endif
