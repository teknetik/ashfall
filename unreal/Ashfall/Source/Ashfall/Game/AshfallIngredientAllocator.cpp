#include "Game/AshfallIngredientAllocator.h"

#include "Game/AshfallShopModel.h"

namespace AshfallAllocation
{
	struct FSearch
	{
		const TArray<FAshfallCraftIngredient>& Inputs;
		const TArray<TArray<FName>>& Candidates;
		TMap<FName, int32>& Remaining;
		TMap<FName, int32>& Chosen;

		bool Run(int32 InputIndex, int32 Unit)
		{
			if (InputIndex == Inputs.Num())
			{
				return true;
			}
			const FAshfallCraftIngredient& Input = Inputs[InputIndex];
			if (Unit == Input.Quantity)
			{
				return Run(InputIndex + 1, 0);
			}
			const int64 Need = int64(Input.Quantity) - Unit;
			int64 Available = 0;
			for (const FName& Id : Candidates[InputIndex])
			{
				Available += Remaining[Id];
			}
			if (Available < Need)
			{
				return false;
			}
			for (const FName& Id : Candidates[InputIndex])
			{
				if (Remaining[Id] < 1)
				{
					continue;
				}
				Remaining[Id]--;
				Chosen.FindOrAdd(Id)++;
				if (Run(InputIndex, Unit + 1))
				{
					return true;
				}
				Remaining[Id]++;
				if (--Chosen[Id] == 0)
				{
					Chosen.Remove(Id);
				}
			}
			return false;
		}
	};
}

bool FAshfallIngredientAllocator::TryAllocate(const TArray<FAshfallCraftIngredient>* Inputs, const TArray<FAshfallItemSpec>* Catalog,
	TFunctionRef<int32(FName)> Quantity, FConsumption& OutConsumption)
{
	OutConsumption.Reset();
	if (!Inputs || !Catalog)
	{
		return false;
	}
	for (const FAshfallCraftIngredient& Input : *Inputs)
	{
		if (Input.Quantity < 1 || (!Input.IsItem() && !Input.IsTag()))
		{
			return false;
		}
	}
	TArray<const FAshfallItemSpec*> Items;
	for (const FAshfallItemSpec& Item : *Catalog)
	{
		if (!Item.Id.IsNone())
		{
			Items.Add(&Item);
		}
	}
	TMap<FName, int32> Remaining;
	for (const FAshfallItemSpec* Item : Items)
	{
		if (!Remaining.Contains(Item->Id))
		{
			Remaining.Add(Item->Id, FMath::Max(0, Quantity(Item->Id)));
		}
	}
	TArray<TArray<FName>> Candidates;
	Candidates.SetNum(Inputs->Num());
	for (int32 InputIndex = 0; InputIndex < Inputs->Num(); ++InputIndex)
	{
		const FAshfallCraftIngredient& Input = (*Inputs)[InputIndex];
		TArray<TPair<int32, int32>> Matches; // (catalog index, sell price): stable order by price then index
		for (int32 Index = 0; Index < Items.Num(); ++Index)
		{
			const FAshfallItemSpec& Item = *Items[Index];
			if (Input.IsItem() ? Item.Id == Input.ItemName() : Item.HasTag(Input.Id))
			{
				Matches.Emplace(Index, Item.SellPrice);
			}
		}
		Matches.StableSort([](const TPair<int32, int32>& A, const TPair<int32, int32>& B) { return A.Value < B.Value; });
		int64 Available = 0;
		for (const TPair<int32, int32>& Match : Matches)
		{
			const FName Id = Items[Match.Key]->Id;
			if (!Candidates[InputIndex].Contains(Id))
			{
				Candidates[InputIndex].Add(Id);
				Available += Remaining[Id];
			}
		}
		if (Available < Input.Quantity)
		{
			return false;
		}
	}
	TMap<FName, int32> Chosen;
	AshfallAllocation::FSearch Search{ *Inputs, Candidates, Remaining, Chosen };
	if (!Search.Run(0, 0))
	{
		return false;
	}
	for (const FAshfallItemSpec* Item : Items)
	{
		if (const int32* Units = Chosen.Find(Item->Id))
		{
			OutConsumption.Emplace(Item->Id, *Units);
		}
	}
	return true;
}

bool FAshfallIngredientAllocator::TryAllocate(const TArray<FAshfallCraftIngredient>& Inputs, const TArray<FAshfallItemSpec>& Catalog,
	const FAshfallShopModel& Shop, FConsumption& OutConsumption)
{
	return TryAllocate(&Inputs, &Catalog, [&Shop](FName Id) { return Shop.Quantity(Id); }, OutConsumption);
}
