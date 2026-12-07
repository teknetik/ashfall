#include "Characters/AshfallWardrobeData.h"

FPrimaryAssetId UAshfallClothingItemData::GetPrimaryAssetId() const
{
	const FName ResolvedId = ItemId.IsNone() ? GetFName() : ItemId;
	return FPrimaryAssetId(TEXT("AshfallClothingItem"), ResolvedId);
}
