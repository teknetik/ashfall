// Shared helpers for the Ashfall.Orders and Ashfall.Journal tests (ports of the Unity field-order Edit Mode tests): the shipped
// order set, the C# test rigs (pack + character + crafting model) and a small quest state. Header-only, inline.
#pragma once

#include "Tests/AshfallCraftingTestSupport.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallFieldOrderProgress.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallQuestConditions.h"

namespace AshfallOrdersTests
{
	using namespace AshfallCraftingTests;

	inline const TCHAR* Vest = TEXT("order_nothing_off_the_shelf");

	inline const FAshfallFieldOrderSet& ShippedOrders()
	{
		static FAshfallFieldOrderSet Set;
		static bool bLoaded = false;
		if (!bLoaded)
		{
			FString Error;
			bLoaded = FAshfallFieldOrderSet::LoadFile(AshfallTests::PortData(TEXT("ward_field_orders.json")), Set, Error);
			checkf(bLoaded, TEXT("ward_field_orders.json: %s"), *Error);
		}
		return Set;
	}

	/** A fresh copy (C# Object.Instantiate); the shipped asset otherwise. */
	inline TSharedRef<FAshfallFieldOrderSet> Orders() { return MakeShared<FAshfallFieldOrderSet>(ShippedOrders()); }

	inline TArray<FString> Ids(const TArray<const FAshfallFieldOrder*>& List)
	{
		TArray<FString> Result;
		for (const FAshfallFieldOrder* O : List) Result.Add(O ? O->Id : FString());
		return Result;
	}

	inline TArray<FString> OrderIds(const FAshfallFieldOrderSet& Set)
	{
		TArray<FString> Result;
		for (const FAshfallFieldOrder& O : Set.Orders) Result.Add(O.Id);
		return Result;
	}

	inline bool Has(const FString& Text, const TCHAR* Part) { return Text.Contains(Part, ESearchCase::CaseSensitive); }

	inline void StageIs(FAutomationTestBase& Test, const FString& What, EAshfallOrderStage Actual, EAshfallOrderStage Expected)
	{
		Test.TestTrue(FString::Printf(TEXT("%s: %s (expected %s)"), *What, AshfallOrderStageName(Actual), AshfallOrderStageName(Expected)), Actual == Expected);
	}

	inline void IdIs(FAutomationTestBase& Test, const FString& What, const FAshfallFieldOrder* Order, const TCHAR* Expected)
	{
		Test.TestTrue(FString::Printf(TEXT("%s: %s (expected %s)"), *What, Order ? *Order->Id : TEXT("null"), Expected),
			Order && Order->Id.Equals(Expected, ESearchCase::CaseSensitive));
	}

	inline FAshfallFieldOrderState RoundTrip(FAutomationTestBase& Test, const FAshfallFieldOrderState& State)
	{
		FAshfallFieldOrderState Back;
		FString Error;
		Test.TestTrue(*Error, FAshfallFieldOrderState::FromJsonString(State.ToJsonString(), Back, Error));
		return Back;
	}

	inline FAshfallFieldOrderState Parse(FAutomationTestBase& Test, const TCHAR* Json)
	{
		FAshfallFieldOrderState S;
		FString Error;
		Test.TestTrue(*Error, FAshfallFieldOrderState::FromJsonString(Json, S, Error));
		return S;
	}

	inline FAshfallNpcDefinition Npc(const FString& Id)
	{
		FAshfallNpcDefinition Definition;
		FString Error;
		const bool bOk = FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(*(Id + TEXT(".json"))), Definition, Error);
		checkf(bOk, TEXT("%s: %s"), *Id, *Error);
		return Definition;
	}

	/** C# Run of FieldOrderTests: pack, a colonist with engineering 20, the timer route, the shipped orders. */
	struct FOrderRun
	{
		TArray<FAshfallItemSpec> Items;
		TSharedRef<FAshfallCraftingCatalog> Catalog;
		FAshfallCharacterCatalog CharacterCatalog;
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		TUniquePtr<FAshfallCraftingModel> Model;
		TUniquePtr<FAshfallFieldOrderProgress> Progress;
		TSet<FName> Collected;

		explicit FOrderRun(TSharedRef<const FAshfallFieldOrderSet> Set = Orders(), TSharedRef<FAshfallCraftingCatalog> InCatalog = Data(),
			const TArray<FAshfallItemSpec>* InItems = nullptr, bool bCharacter = true, bool bTimer = true)
			: Items(InItems ? *InItems : City().Items), Catalog(InCatalog)
		{
			Pack = NewPack(Items);
			if (bCharacter)
			{
				FAshfallCharacterSkill& Skill = CharacterCatalog.Skills.AddDefaulted_GetRef();
				Skill.Id = TEXT("engineering");
				Skill.Initial = 20;
				Character = MakeUnique<FAshfallCharacterModel>(CharacterCatalog, *Pack);
			}
			Model = MakeUnique<FAshfallCraftingModel>(Catalog, Items, *Pack, [] { return true; }, FString(), Character.Get());
			if (bTimer) Model->HandsOnAvailable = [](const FString&) { return false; };
			Progress = MakeUnique<FAshfallFieldOrderProgress>(Set);
		}
		FAshfallShopModel& P() const { return *Pack; }
		FAshfallCraftingModel& M() const { return *Model; }
		FAshfallFieldOrderProgress& O() const { return *Progress; }
		FAshfallFieldOrderProgress::FCollected CollectedFn() const
		{
			return [this](FName Id) { return Collected.Contains(Id) || Pack->Quantity(Id) > 0; };
		}
		TArray<const FAshfallFieldOrder*> Advance() { return Progress->Advance(Model.Get(), CollectedFn()); }
		EAshfallOrderStage Stage() const { return Progress->Stage(Model.Get(), Pack.Get()); }
		FString Objective() const { return Progress->Objective(Model.Get(), Pack.Get()); }
		FString Guidance() const { return Progress->GuidanceKey(Model.Get(), Pack.Get()); }
		void RunCraft(FAutomationTestBase& Test, const TCHAR* Recipe, int32 N = 1)
		{
			Model->Unlock(Recipe);
			for (int32 I = 0; I < N; I++)
			{
				FString Reason;
				Test.TestTrue(FString::Printf(TEXT("%s: %s"), Recipe, *Reason), Model->TryCraft(Recipe, At(*Model, Recipe), Reason));
			}
		}
		bool Fit(const TCHAR* Item)
		{
			FString Reason;
			return Model->TryFit(FName(Item), Reason);
		}
	};

	/** The C# IQuestState test double (OpeningPacingTests/IdentifyTests State). */
	struct FTestQuestState : IAshfallQuestState
	{
		bool bPrimer = true, bPistol = true, bReported = false;
		FString Order;
		EAshfallOrderStage StageValue = EAshfallOrderStage::NotStarted;
		TSet<FString> Flags, ItemSet, Recipes;
		TMap<FString, EAshfallOrderStage> Errands;
		bool IsPrimerComplete() const override { return bPrimer; }
		bool HasPistol() const override { return bPistol; }
		FString GetCurrentOrderId() const override { return Order; }
		EAshfallOrderStage GetStage() const override { return StageValue; }
		bool IsCurrentReported() const override { return bReported; }
		bool HasFlag(const FString& Id) const override { return Flags.Contains(Id); }
		bool HasItem(const FString& Id) const override { return ItemSet.Contains(Id); }
		bool KnowsRecipe(const FString& Id) const override { return Recipes.Contains(Id); }
		EAshfallOrderStage GetErrandStage(const FString& Id) const override
		{
			const EAshfallOrderStage* S = Errands.Find(Id);
			return S ? *S : EAshfallOrderStage::NotStarted;
		}
	};
}

#endif
