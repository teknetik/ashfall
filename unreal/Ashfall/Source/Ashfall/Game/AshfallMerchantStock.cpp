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
	return (Profile.bSupplies && Profile.Stocks(Item))
		|| ((Profile.bSalvage || Profile.BuysExtra(Item)) && FAshfallShopModel::BuysAsSalvage(&Item));
}

static int32 ScaledCounterPrice(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile, bool bSelling)
{
	const int32 Base = bSelling
		? Item.SellPrice
		: (FAshfallMerchantStock::UsesPartsPrice(Item, Profile) ? Item.PartsPrice : Item.BuyPrice);
	if (Base <= 0)
	{
		return 0;
	}
	const bool bAligned = Profile.IsAligned(Item);
	const float Scale = bSelling
		? (bAligned ? Profile.AlignedSellPriceScale : Profile.SellPriceScale)
		: (bAligned ? Profile.AlignedBuyPriceScale : Profile.BuyPriceScale);
	return FMath::Max(1, FMath::RoundToInt(float(Base) * FMath::Max(0.1f, Scale)));
}

int32 FAshfallMerchantStock::Price(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile, bool bSelling)
{
	int32 Adjusted = ScaledCounterPrice(Item, Profile, bSelling);
	if (Adjusted <= 0)
	{
		return 0;
	}
	if (bSelling && CanBuy(Item, Profile))
	{
		const int32 CounterBuy = ScaledCounterPrice(Item, Profile, false);
		if (CounterBuy > 1 && Adjusted >= CounterBuy)
		{
			Adjusted = CounterBuy - 1;
		}
	}
	return Adjusted;
}

bool FAshfallMerchantStock::HasSpecialistRate(const FAshfallItemSpec& Item, const FAshfallShopProfile& Profile, bool bSelling)
{
	if (!Profile.IsAligned(Item))
	{
		return false;
	}
	return bSelling ? Profile.AlignedSellPriceScale > 1.01f : Profile.AlignedBuyPriceScale < 0.99f;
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
