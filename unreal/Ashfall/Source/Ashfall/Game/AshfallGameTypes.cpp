#include "Game/AshfallGameTypes.h"

#include "Game/AshfallGameLog.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallGameTypes)

DEFINE_LOG_CATEGORY(LogAshfallGame);

bool FAshfallShopProfile::Stocks(const FAshfallItemSpec& Item) const
{
	for (const FString& Tag : ExcludeTags)
	{
		if (!Tag.IsEmpty() && Item.HasTag(Tag))
		{
			return false;
		}
	}
	if (StockTags.Num() == 0)
	{
		return true;
	}
	for (const FString& Tag : StockTags)
	{
		if (!Tag.IsEmpty() && Item.HasTag(Tag))
		{
			return true;
		}
	}
	return false;
}

bool FAshfallShopProfile::BuysMade(const FAshfallItemSpec& Item) const
{
	for (const FString& Tag : BuysMadeTags)
	{
		if (!Tag.IsEmpty() && Item.HasTag(Tag))
		{
			return true;
		}
	}
	return false;
}

bool FAshfallShopProfile::IsAligned(const FAshfallItemSpec& Item) const
{
	for (const FString& Tag : PreferredTags)
	{
		if (!Tag.IsEmpty() && Item.HasTag(Tag))
		{
			return true;
		}
	}
	return false;
}

bool FAshfallShopProfile::BuysExtra(const FAshfallItemSpec& Item) const
{
	for (const FString& Tag : ExtraBuyTags)
	{
		if (!Tag.IsEmpty() && Item.HasTag(Tag))
		{
			return true;
		}
	}
	return false;
}
