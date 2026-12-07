#include "Game/AshfallShopModel.h"

namespace AshfallShop
{
	static const TCHAR* Times = TEXT("×");

	static FString Plural(int64 Value) { return Value == 1 ? FString() : FString(TEXT("s")); }

	static FString StackLimitMessage(const FAshfallItemSpec& Item)
	{
		return Item.MaxStack > 0
			? FString::Printf(TEXT("Your pack cannot hold more %s (limit %d)."), *Item.Name, Item.MaxStack)
			: FString(TEXT("Your pack cannot hold that many."));
	}
}

bool FAshfallShopModel::Initialize(const TArray<FAshfallItemSpec>& Definitions, int32 InCredits, FString* OutError)
{
	Items.Reset();
	Quantities.Reset();
	Order.Reset();
	Credits = Purchases = Sales = 0;

	auto Fail = [&](const TCHAR* Why)
	{
		Items.Reset();
		Quantities.Reset();
		Order.Reset();
		if (OutError)
		{
			*OutError = Why;
		}
		return false;
	};

	if (InCredits < 0)
	{
		return Fail(TEXT("Starting credits cannot be negative."));
	}
	for (const FAshfallItemSpec& Item : Definitions)
	{
		if (Item.Id.IsNone())
		{
			continue;
		}
		if (Items.Contains(Item.Id))
		{
			return Fail(TEXT("Item ids must be unique."));
		}
		if (Item.BuyPrice < 0 || Item.SellPrice < 0 || Item.PartsPrice < 0 || Item.StartingQuantity < 0 || Item.MaxStack < 0 || Item.WeightKg < 0.f
			|| (Item.MaxStack > 0 && Item.StartingQuantity > Item.MaxStack))
		{
			return Fail(TEXT("Prices, quantities and caps must be valid."));
		}
		Items.Add(Item.Id, Item);
		Quantities.Add(Item.Id, Item.StartingQuantity);
		Order.Add(Item.Id);
	}
	Credits = InCredits;
	return true;
}

int32 FAshfallShopModel::Quantity(FName Id) const
{
	const int32* Found = Quantities.Find(Id);
	return Found ? *Found : 0;
}

const FAshfallItemSpec* FAshfallShopModel::Spec(FName Id) const
{
	return Items.Find(Id);
}

float FAshfallShopModel::PackWeightKg() const
{
	float Total = 0.f;
	for (const TPair<FName, int32>& Pair : Quantities)
	{
		Total += Pair.Value * Items[Pair.Key].WeightKg;
	}
	return Total;
}

int32 FAshfallShopModel::Room(FName Id) const
{
	const FAshfallItemSpec* Item = Spec(Id);
	if (!Item)
	{
		return 0;
	}
	return Item->MaxStack > 0 ? FMath::Max(0, Item->MaxStack - Quantity(Id)) : MAX_int32 - Quantity(Id);
}

bool FAshfallShopModel::BuysAsSalvage(const FAshfallItemSpec* Item)
{
	return Item && Item->bSellOnly && !Item->bExcludeFromTrade && Item->SellPrice > 0;
}

bool FAshfallShopModel::SellsAsPart(const FAshfallItemSpec* Item)
{
	return Item && Item->PartsPrice > 0 && Item->Rarity != EAshfallItemRarity::Rare && !Item->bExcludeFromTrade;
}

bool FAshfallShopModel::BuyPart(FName Id, int32 Count, FString& OutMessage, const FString& Vendor, int32 UnitPriceOverride)
{
	const FAshfallItemSpec* Item = Spec(Id);
	if (!Item)
	{
		OutMessage = TEXT("That item is not available.");
		return false;
	}
	if (!SellsAsPart(Item))
	{
		OutMessage = Item->Rarity == EAshfallItemRarity::Rare
			? FString::Printf(TEXT("%s does not stock %s. Rare parts only come out of the Berms."), *Vendor, *Item->Name)
			: FString::Printf(TEXT("%s does not stock %s."), *Vendor, *Item->Name);
		return false;
	}
	if (Count < 1)
	{
		OutMessage = TEXT("Choose at least one part to buy.");
		return false;
	}
	const int32 UnitPrice = UnitPriceOverride >= 0 ? UnitPriceOverride : Item->PartsPrice;
	const int64 Total = int64(UnitPrice) * Count;
	if (Total > Credits)
	{
		const FString What = Count == 1 ? Item->Name : FString::Printf(TEXT("%d %s %s"), Count, AshfallShop::Times, *Item->Name);
		OutMessage = FString::Printf(TEXT("You need %lld more credits for %s."), Total - Credits, *What);
		return false;
	}
	if (Room(Id) < Count)
	{
		OutMessage = AshfallShop::StackLimitMessage(*Item);
		return false;
	}
	if (Purchases == MAX_int32)
	{
		OutMessage = TEXT("This trade cannot be completed.");
		return false;
	}
	FString Reason;
	if (!TryApply({ FChange(Id, Count) }, -int32(Total), Reason))
	{
		OutMessage = Reason.Contains(TEXT("capacity")) ? Reason : FString(TEXT("This trade cannot be completed."));
		return false;
	}
	++Purchases;
	OutMessage = Count == 1
		? FString::Printf(TEXT("Bought %s for %lld credit%s."), *Item->Name, Total, *AshfallShop::Plural(Total))
		: FString::Printf(TEXT("Bought %d %s %s for %lld credits."), Count, AshfallShop::Times, *Item->Name, Total);
	return true;
}

bool FAshfallShopModel::CanApply(const TArray<FChange>& Changes, int32 CreditDelta, FString& OutReason) const
{
	TMap<FName, int32> Next;
	int32 NewCredits = 0;
	return Validate(Changes, CreditDelta, Next, NewCredits, OutReason);
}

bool FAshfallShopModel::TryApply(const TArray<FChange>& Changes, int32 CreditDelta, FString& OutReason)
{
	TMap<FName, int32> Next;
	int32 NewCredits = 0;
	if (!Validate(Changes, CreditDelta, Next, NewCredits, OutReason))
	{
		return false;
	}
	Credits = NewCredits;
	for (const TPair<FName, int32>& Pair : Next)
	{
		Quantities.FindOrAdd(Pair.Key) = Pair.Value;
	}
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallShopModel::Validate(const TArray<FChange>& Changes, int32 CreditDelta, TMap<FName, int32>& OutNext, int32& OutCredits, FString& OutReason) const
{
	OutNext.Reset();
	OutCredits = 0;

	// C# uses checked arithmetic: an overflow is reported before any other failure.
	const int64 CreditSum = int64(Credits) + int64(CreditDelta);
	if (CreditSum > MAX_int32 || CreditSum < MIN_int32)
	{
		OutReason = TEXT("overflow");
		return false;
	}
	OutCredits = int32(CreditSum);
	if (OutCredits < 0)
	{
		OutReason = TEXT("insufficient_credits");
		return false;
	}

	TMap<FName, int64> Deltas;
	TArray<FName> DeltaOrder;
	for (const FChange& Change : Changes)
	{
		if (Change.Key.IsNone() || !Items.Contains(Change.Key))
		{
			OutReason = TEXT("unknown_item");
			return false;
		}
		if (!Deltas.Contains(Change.Key))
		{
			DeltaOrder.Add(Change.Key);
		}
		Deltas.FindOrAdd(Change.Key) += Change.Value;
	}
	for (const FName& Key : DeltaOrder)
	{
		const int64 NewQuantity = int64(Quantity(Key)) + Deltas[Key];
		if (NewQuantity < 0)
		{
			OutReason = TEXT("insufficient_items");
			return false;
		}
		if (NewQuantity > MAX_int32)
		{
			OutReason = TEXT("overflow");
			return false;
		}
		OutNext.Add(Key, int32(NewQuantity));
	}
	for (const TPair<FName, int32>& Pair : OutNext)
	{
		const int32 Cap = Items[Pair.Key].MaxStack;
		if (Cap > 0 && Pair.Value > Cap)
		{
			OutReason = TEXT("stack_full");
			return false;
		}
	}
	if (CapacityFailure)
	{
		TMap<FName, int32> Projected = Quantities;
		for (const TPair<FName, int32>& Pair : OutNext)
		{
			Projected.FindOrAdd(Pair.Key) = Pair.Value;
		}
		const FString Failure = CapacityFailure(Projected);
		if (!Failure.IsEmpty())
		{
			OutReason = Failure;
			return false;
		}
	}
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallShopModel::Grant(FName Id, int32 InQuantity, int32 InCredits, FString& OutMessage)
{
	if (InQuantity < 0 || InCredits < 0)
	{
		OutMessage = TEXT("Rewards cannot be negative.");
		return false;
	}
	if (InQuantity > 0 && (Id.IsNone() || !Items.Contains(Id)))
	{
		OutMessage = TEXT("That item is not available.");
		return false;
	}
	TArray<FChange> Changes;
	if (InQuantity > 0)
	{
		Changes.Add(FChange(Id, InQuantity));
	}
	FString Reason;
	if (!TryApply(Changes, InCredits, Reason))
	{
		OutMessage = Reason.Contains(TEXT("capacity")) ? Reason : FString(TEXT("This reward cannot be added."));
		return false;
	}
	OutMessage = FString::Printf(TEXT("Received %d credits"), InCredits)
		+ (InQuantity > 0 ? FString::Printf(TEXT(" and %d %s %s."), InQuantity, AshfallShop::Times, *Items[Id].Name) : FString(TEXT(".")));
	return true;
}

bool FAshfallShopModel::Remove(FName Id, int32 InQuantity, FString& OutMessage)
{
	if (InQuantity <= 0 || Id.IsNone() || !Items.Contains(Id))
	{
		OutMessage = TEXT("Invalid item or quantity.");
		return false;
	}
	FString Reason;
	if (Quantity(Id) < InQuantity || !TryApply({ FChange(Id, -InQuantity) }, 0, Reason))
	{
		OutMessage = TEXT("Not enough items carried.");
		return false;
	}
	OutMessage = FString::Printf(TEXT("Removed %d %s %s."), InQuantity, AshfallShop::Times, *Items[Id].Name);
	return true;
}

bool FAshfallShopModel::RemoveCredits(int32 Amount, FString& OutMessage)
{
	if (Amount <= 0)
	{
		OutMessage = TEXT("Amount must be positive.");
		return false;
	}
	FString Reason;
	if (Credits < Amount || !TryApply({}, -Amount, Reason))
	{
		OutMessage = TEXT("Not enough credits.");
		return false;
	}
	OutMessage = FString::Printf(TEXT("Removed %d credits."), Amount);
	return true;
}

bool FAshfallShopModel::Trade(FName Id, bool bBuy, FString& OutMessage, const FString& Vendor, int32 UnitPriceOverride)
{
	const FAshfallItemSpec* Item = Spec(Id);
	if (!Item)
	{
		OutMessage = TEXT("That item is not available.");
		return false;
	}
	if (!bBuy)
	{
		return Sell(Id, 1, OutMessage, UnitPriceOverride);
	}
	if (Item->bExcludeFromTrade)
	{
		OutMessage = TEXT("This item is not tradeable.");
		return false;
	}
	if (Item->bSellOnly)
	{
		OutMessage = FString::Printf(TEXT("%s buys %s but does not stock it."), *Vendor, *Item->Name);
		return false;
	}
	const int32 Price = UnitPriceOverride >= 0 ? UnitPriceOverride : Item->BuyPrice;
	if (Credits < Price)
	{
		OutMessage = FString::Printf(TEXT("You need %d more credits for %s."), Price - Credits, *Item->Name);
		return false;
	}
	if (Room(Id) < 1)
	{
		OutMessage = AshfallShop::StackLimitMessage(*Item);
		return false;
	}
	if (Purchases == MAX_int32)
	{
		OutMessage = TEXT("This trade cannot be completed.");
		return false;
	}
	FString Reason;
	if (!TryApply({ FChange(Id, 1) }, -Price, Reason))
	{
		if (Reason.Contains(TEXT("capacity")))
		{
			OutMessage = Reason;
		}
		else if (Reason == TEXT("stack_full") && Item->MaxStack > 0)
		{
			OutMessage = AshfallShop::StackLimitMessage(*Item);
		}
		else
		{
			OutMessage = TEXT("This trade cannot be completed.");
		}
		return false;
	}
	++Purchases;
	OutMessage = FString::Printf(TEXT("Bought %s for %d credit%s."), *Item->Name, Price, *AshfallShop::Plural(Price));
	return true;
}

bool FAshfallShopModel::Sell(FName Id, int32 Count, FString& OutMessage, int32 UnitPriceOverride)
{
	const FAshfallItemSpec* Item = Spec(Id);
	if (!Item)
	{
		OutMessage = TEXT("That item is not available.");
		return false;
	}
	if (Item->bExcludeFromTrade)
	{
		OutMessage = TEXT("This item is not tradeable.");
		return false;
	}
	if (Count < 1)
	{
		OutMessage = TEXT("Choose at least one item to sell.");
		return false;
	}
	const int32 Held = Quantity(Id);
	if (Held < Count)
	{
		OutMessage = Held < 1
			? FString::Printf(TEXT("You have no %s to sell."), *Item->Name)
			: FString::Printf(TEXT("You carry only %d %s."), Held, *Item->Name);
		return false;
	}
	const int32 UnitPrice = UnitPriceOverride >= 0 ? UnitPriceOverride : Item->SellPrice;
	const int64 Total = int64(UnitPrice) * Count;
	FString Reason;
	if (Total > MAX_int32 || Sales == MAX_int32 || !TryApply({ FChange(Id, -Count) }, int32(Total), Reason))
	{
		OutMessage = TEXT("This trade cannot be completed.");
		return false;
	}
	++Sales;
	OutMessage = Count == 1
		? FString::Printf(TEXT("Sold %s for %lld credit%s."), *Item->Name, Total, *AshfallShop::Plural(Total))
		: FString::Printf(TEXT("Sold %d %s %s for %lld credits."), Count, AshfallShop::Times, *Item->Name, Total);
	return true;
}

void FAshfallShopModel::Restore(int32 InCredits, int32 InPurchases, int32 InSales, const TArray<FChange>& InCarried)
{
	Credits = FMath::Max(0, InCredits);
	Purchases = FMath::Max(0, InPurchases);
	Sales = FMath::Max(0, InSales);
	for (TPair<FName, int32>& Pair : Quantities)
	{
		Pair.Value = 0;
	}
	for (const FChange& Pair : InCarried)
	{
		const FAshfallItemSpec* Item = Spec(Pair.Key);
		if (!Item)
		{
			continue;
		}
		int32 Q = FMath::Max(0, Pair.Value);
		if (Item->MaxStack > 0)
		{
			Q = FMath::Min(Q, Item->MaxStack);
		}
		Quantities.FindOrAdd(Pair.Key) = Q;
	}
}

TArray<FAshfallShopModel::FChange> FAshfallShopModel::Carried() const
{
	TArray<FChange> Result;
	for (const FName& Id : Order)
	{
		const int32 Q = Quantity(Id);
		if (Q > 0)
		{
			Result.Add(FChange(Id, Q));
		}
	}
	return Result;
}
