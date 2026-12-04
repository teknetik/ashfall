// FAshfallCraftingModel: the recipe pin (C# CraftingModel.Pin.cs).
#include "Game/AshfallCraftingModel.h"

#include "Game/AshfallIngredientAllocator.h"
#include "Game/AshfallShopModel.h"

bool FAshfallCraftingModel::SetPinnedRecipe(const FString& RecipeId)
{
	if (RecipeId.Equals(PinnedRecipeIdValue, ESearchCase::CaseSensitive) || (!RecipeId.IsEmpty() && !Knows(RecipeId)))
	{
		return false;
	}
	PinnedRecipeIdValue = RecipeId;
	Changed.Broadcast();
	return true;
}

TArray<FAshfallCraftIngredient> FAshfallCraftingModel::PendingInputs(const FAshfallCraftRecipe* InRecipe) const
{
	if (!InRecipe)
	{
		return TArray<FAshfallCraftIngredient>();
	}
	return OnBenchRecipe(InRecipe->Id) ? AssemblyWaitingFor() : InRecipe->Inputs;
}

TArray<const FAshfallItemSpec*> FAshfallCraftingModel::MatchingItems(const FAshfallCraftIngredient& Input) const
{
	TArray<const FAshfallItemSpec*> Result;
	for (const FAshfallItemSpec& It : ItemList)
	{
		if (FAshfallRecipePartProgress::Matches(Input, &It))
		{
			Result.Add(&It);
		}
	}
	return Result;
}

TArray<FAshfallRecipePartProgress> FAshfallCraftingModel::PartsFor(const FAshfallCraftRecipe* InRecipe) const
{
	TArray<FAshfallRecipePartProgress> Result;
	if (!InRecipe)
	{
		return Result;
	}
	TArray<FAshfallCraftIngredient> Requirements;
	for (const FAshfallCraftIngredient& I : PendingInputs(InRecipe))
	{
		if (I.Quantity > 0)
		{
			Requirements.Add(I);
		}
	}
	TArray<TOptional<FAshfallCraftIngredient>> Covered;
	Covered.SetNum(Requirements.Num());
	// Exact parts before interchangeable tags; the allocator can reassign earlier choices while counting coverage, so one
	// item is never counted toward two requirements.
	TArray<int32> Order;
	for (int32 Index = 0; Index < Requirements.Num(); ++Index)
	{
		Order.Add(Index);
	}
	Order.StableSort([&Requirements](int32 A, int32 B) { return Requirements[A].IsItem() && !Requirements[B].IsItem(); });
	for (const int32 Index : Order)
	{
		const FAshfallCraftIngredient& Input = Requirements[Index];
		Covered[Index] = FAshfallCraftIngredient(Input.Kind, Input.Id, 0);
		const int32 Limit = FMath::Min(Available(Input), Input.Quantity);
		while (Covered[Index]->Quantity < Limit)
		{
			Covered[Index]->Quantity++;
			TArray<FAshfallCraftIngredient> Lines;
			for (const TOptional<FAshfallCraftIngredient>& Line : Covered)
			{
				if (Line.IsSet() && Line->Quantity > 0)
				{
					Lines.Add(Line.GetValue());
				}
			}
			FAshfallIngredientAllocator::FConsumption Ignored;
			if (FAshfallIngredientAllocator::TryAllocate(&Lines, &ItemList, [this](FName Id) { return Pool(Id); }, Ignored))
			{
				continue;
			}
			Covered[Index]->Quantity--;
			break;
		}
	}
	for (int32 Index = 0; Index < Requirements.Num(); ++Index)
	{
		const FAshfallCraftIngredient& Input = Requirements[Index];
		int64 Carried = 0;
		for (const FAshfallItemSpec* It : MatchingItems(Input))
		{
			Carried += PackRef.Quantity(It->Id);
		}
		FAshfallRecipePartProgress& Row = Result.AddDefaulted_GetRef();
		Row.Input = Input;
		Row.Carried = int32(FMath::Min<int64>(MAX_int32, Carried));
		Row.Locker = FromReserve(Input);
		Row.Needed = Input.Quantity - Covered[Index]->Quantity;
	}
	return Result;
}
