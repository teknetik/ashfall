#include "Game/AshfallMerchantStock.h"

#include "Game/AshfallShopModel.h"

const TCHAR* FAshfallMerchantStock::MadeTag = TEXT("made");

bool FAshfallMerchantStock::IsMagazine(const FAshfallItemSpec& Item)
{
	return Item.HasTag(TEXT("magazine"));
}

bool FAshfallMerchantStock::UsesPartsPrice(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile)
{
	return Profile.bParts && FAshfallShopModel::SellsAsPart(&Item);
}

bool FAshfallMerchantStock::CanBuy(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile)
{
	return !Item.bExcludeFromTrade && !IsMagazine(Item)
		&& (UsesPartsPrice(Item, Profile) || (Profile.bSupplies && Profile.Stocks(Item) && !Item.bSellOnly && Item.BuyPrice > 0));
}

bool FAshfallMerchantStock::CanSell(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile)
{
	if (Item.bExcludeFromTrade || IsMagazine(Item) || Item.SellPrice <= 0)
	{
		return false;
	}
	if (Item.HasTag(MadeTag))
	{
		return Profile.BuysMade(Item);
	}
	return (Profile.bSupplies && Profile.Stocks(Item)) || (Profile.bSalvage && FAshfallShopModel::BuysAsSalvage(&Item));
}

int32 FAshfallMerchantStock::Price(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile, bool bSelling)
{
	return bSelling ? Item.SellPrice : UsesPartsPrice(Item, Profile) ? Item.PartsPrice : Item.BuyPrice;
}

TArray<const FAshfallItemSpec*> FAshfallMerchantStock::Items(const FAshfallShopModel& Pack, const FAshfallShopProfile& Profile, bool bSelling)
{
	TArray<const FAshfallItemSpec*> Result;
	for (const FName& Id : Pack.GetOrder())
	{
		const FAshfallItemSpec* Item = Pack.Spec(Id);
		if (!Item)
		{
			continue;
		}
		const bool bListed = bSelling ? CanSell(*Item, Profile) && Pack.Quantity(Id) > 0 : CanBuy(*Item, Profile);
		if (bListed)
		{
			Result.Add(Item);
		}
	}
	return Result;
}
