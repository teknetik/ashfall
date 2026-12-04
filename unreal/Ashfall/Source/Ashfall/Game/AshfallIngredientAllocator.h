// Complete deterministic allocation of recipe inputs over a shared inventory pool (pack, or pack plus locker). Translation
// of Unity Scripts/Crafting/IngredientAllocator.cs. A failed branch restores its own unit, so one carried item is never
// counted toward two lines.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallGameTypes.h"

class FAshfallShopModel;

struct ASHFALL_API FAshfallIngredientAllocator
{
	using FConsumption = TArray<TPair<FName, int32>>;

	/**
	 * C# TryAllocate. Null Inputs/Catalog (C# null) or any input with quantity < 1 or a kind other than item/tag fail.
	 * Candidates per line: items matching the id (item) or carrying the tag, cheapest sellPrice first, then catalog order.
	 * OutConsumption lists (item, units) in catalog order.
	 */
	static bool TryAllocate(const TArray<FAshfallCraftIngredient>* Inputs, const TArray<FAshfallItemSpec>* Catalog,
		TFunctionRef<int32(FName)> Quantity, FConsumption& OutConsumption);
	static bool TryAllocate(const TArray<FAshfallCraftIngredient>& Inputs, const TArray<FAshfallItemSpec>& Catalog,
		TFunctionRef<int32(FName)> Quantity, FConsumption& OutConsumption)
	{
		return TryAllocate(&Inputs, &Catalog, Quantity, OutConsumption);
	}
	/** Over the pack's quantities. */
	static bool TryAllocate(const TArray<FAshfallCraftIngredient>& Inputs, const TArray<FAshfallItemSpec>& Catalog,
		const FAshfallShopModel& Shop, FConsumption& OutConsumption);
};
