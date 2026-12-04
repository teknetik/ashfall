// Shared helpers for the Ashfall.Crafting tests (ports of the Unity crafting Edit Mode tests): the runtime data, a pack, and
// the C# test rig (pack + crafting model on the timer route). Header-only, inline, so any number of test files can use it.
#pragma once

#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallShopModel.h"

namespace AshfallCraftingTests
{
	inline const TCHAR* Station = TEXT("station_field_fabricator");
	inline const TCHAR* GripRecipe = TEXT("recipe_grip_stabilised_pistol");
	using FGive = TArray<TPair<FName, int32>>;

	inline const FAshfallCityCatalog& City()
	{
		static FAshfallCityCatalog Catalog;
		static bool bLoaded = false;
		if (!bLoaded)
		{
			FString Error;
			bLoaded = FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), Catalog, Error);
			checkf(bLoaded, TEXT("city_catalog.json: %s"), *Error);
		}
		return Catalog;
	}

	inline const FAshfallCraftingCatalog& Shipped()
	{
		static FAshfallCraftingCatalog Catalog;
		static bool bLoaded = false;
		if (!bLoaded)
		{
			FString Error;
			bLoaded = FAshfallCraftingCatalog::LoadFile(AshfallTests::PortData(TEXT("ward_crafting.json")), Catalog, Error);
			checkf(bLoaded, TEXT("ward_crafting.json: %s"), *Error);
		}
		return Catalog;
	}

	/** A fresh copy the test may edit (C# Object.Instantiate). */
	inline TSharedRef<FAshfallCraftingCatalog> Data() { return MakeShared<FAshfallCraftingCatalog>(Shipped()); }

	inline const FAshfallCharacterCatalog& Chars()
	{
		static FAshfallCharacterCatalog Catalog;
		static bool bLoaded = false;
		if (!bLoaded)
		{
			FString Error;
			bLoaded = FAshfallCharacterCatalog::LoadFile(AshfallTests::PortData(TEXT("character_catalog.json")), Catalog, Error);
			checkf(bLoaded, TEXT("character_catalog.json: %s"), *Error);
		}
		return Catalog;
	}

	inline TUniquePtr<FAshfallShopModel> NewPack(const TArray<FAshfallItemSpec>& Items, int32 Credits = 25)
	{
		TUniquePtr<FAshfallShopModel> Pack = MakeUnique<FAshfallShopModel>();
		Pack->Initialize(Items, Credits);
		return Pack;
	}

	inline void Give(FAutomationTestBase& Test, FAshfallShopModel& Pack, const FGive& Items)
	{
		FString Reason;
		Test.TestTrue(FString::Printf(TEXT("give (%s)"), *Reason), Pack.TryApply(Items, 0, Reason));
	}

	inline FName N(const TCHAR* Id) { return FName(Id); }

	inline void GiveGripParts(FAutomationTestBase& Test, FAshfallShopModel& Pack)
	{
		Give(Test, Pack, { { N(TEXT("scavenger_pistol_broken")), 1 }, { N(TEXT("droid_servo_damaged")), 1 }, { N(TEXT("scrap_alloy")), 2 }, { N(TEXT("nanite_residue")), 2 } });
	}

	inline TMap<FName, int32> Snapshot(const FAshfallShopModel& Pack)
	{
		TMap<FName, int32> Result;
		for (const FAshfallItemSpec& Item : City().Items)
		{
			Result.Add(Item.Id, Pack.Quantity(Item.Id));
		}
		return Result;
	}

	inline bool SameMap(const TMap<FName, int32>& A, const TMap<FName, int32>& B)
	{
		if (A.Num() != B.Num()) return false;
		for (const TPair<FName, int32>& Pair : A)
		{
			const int32* Other = B.Find(Pair.Key);
			if (!Other || *Other != Pair.Value) return false;
		}
		return true;
	}

	inline TMap<FName, int32> AsMap(const TArray<TPair<FName, int32>>& Pairs)
	{
		TMap<FName, int32> Result;
		for (const TPair<FName, int32>& Pair : Pairs) Result.Add(Pair.Key, Pair.Value);
		return Result;
	}

	inline TArray<FString> Ids(const TArray<const FAshfallCraftRecipe*>& Recipes)
	{
		TArray<FString> Result;
		for (const FAshfallCraftRecipe* R : Recipes) Result.Add(R->Id);
		return Result;
	}

	inline bool SameSet(TArray<FString> A, TArray<FString> B)
	{
		A.Sort();
		B.Sort();
		return A == B;
	}

	/** The C# test rig: pack, model on the timer route (HandsOnAvailable = no bench), optionally every recipe known. */
	struct FRun
	{
		TSharedRef<FAshfallCraftingCatalog> Catalog;
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCraftingModel> Model;
		bool bPistol = true;

		explicit FRun(TSharedRef<FAshfallCraftingCatalog> InCatalog = Data(), bool bTimer = true, bool bUnlockAll = false, FAshfallCharacterModel* Character = nullptr,
			FAshfallShopModel* SharedPack = nullptr)
			: Catalog(InCatalog)
		{
			FAshfallShopModel* P = SharedPack;
			if (!P)
			{
				Pack = NewPack(City().Items);
				P = Pack.Get();
			}
			Model = MakeUnique<FAshfallCraftingModel>(Catalog, City().Items, *P, [this] { return bPistol; }, FString(), Character);
			if (bTimer)
			{
				Model->HandsOnAvailable = [](const FString&) { return false; };
			}
			if (bUnlockAll)
			{
				for (const FAshfallCraftRecipe& R : Catalog->Recipes) Model->Unlock(R.Id);
			}
		}
		FAshfallShopModel& P() const { return Model->Pack(); }
		FAshfallCraftingModel& M() const { return *Model; }
	};
}

namespace AshfallCraftingTests
{
	inline FString At(const FAshfallCraftingModel& Model, const TCHAR* Recipe)
	{
		const FAshfallCraftRecipe* R = Model.Recipe(Recipe);
		return R ? R->StationId : FString(Station);
	}

	inline void Craft(FAutomationTestBase& Test, FAshfallCraftingModel& Model, const TCHAR* Recipe, int32 Times = 1)
	{
		for (int32 Index = 0; Index < Times; ++Index)
		{
			FString Reason;
			const bool bOk = Model.TryCraft(Recipe, At(Model, Recipe), Reason);
			Test.TestTrue(FString::Printf(TEXT("%s: %s"), Recipe, *Reason), bOk);
		}
	}
}


#endif
