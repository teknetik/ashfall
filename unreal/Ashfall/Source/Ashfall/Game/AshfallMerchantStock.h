// What a counter buys and sells (Unity MerchantPanel.cs, static class MerchantStock).
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallGameTypes.h"

class FAshfallShopModel;

struct ASHFALL_API FAshfallMerchantStock
{
	/** Hand-made goods sell only to a trader whose profile names their kind. */
	static const TCHAR* MadeTag;

	static bool IsMagazine(const FAshfallItemSpec& Item);
	static bool UsesPartsPrice(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile);
	static bool CanBuy(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile);
	static bool CanSell(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile);
	static int32 Price(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile, bool bSelling);
	static bool HasSpecialistRate(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile, bool bSelling);

	/** The Buy list (every item the counter sells) or the Sell list (carried items it buys), in catalog order. */
	static TArray<const FAshfallItemSpec*> Items(const FAshfallShopModel& Pack, const FAshfallShopProfile& Profile, bool bSelling);
};
