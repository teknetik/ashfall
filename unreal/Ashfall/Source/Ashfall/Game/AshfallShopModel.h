// The player's credits and pack, with atomic trades. Translation of Unity Scripts/ShopModel.cs; its Edit Mode tests are
// ported in Tests/AshfallShopModelTests.cpp. Plain C++: no UObject, no world.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallGameTypes.h"

class ASHFALL_API FAshfallShopModel
{
public:
	using FChange = TPair<FName, int32>;

	FAshfallShopModel() = default;

	/**
	 * C# constructor. Copies the definitions so later catalog edits cannot change a running session. Returns false (and
	 * leaves the model empty) where C# throws: negative credits, invalid prices/quantities/caps, or duplicate ids.
	 */
	bool Initialize(const TArray<FAshfallItemSpec>& Definitions, int32 InCredits = 25, FString* OutError = nullptr);

	int32 GetCredits() const { return Credits; }
	int32 GetPurchases() const { return Purchases; }
	int32 GetSales() const { return Sales; }

	int32 Quantity(FName Id) const;
	const FAshfallItemSpec* Spec(FName Id) const;
	/** Item ids in definition (catalog) order. */
	const TArray<FName>& GetOrder() const { return Order; }
	float PackWeightKg() const;
	/** How many more of this item the pack can hold (its stack cap), or MAX_int32 - quantity when uncapped. */
	int32 Room(FName Id) const;

	/** Return an empty string when the projected pack fits, or a player-facing failure when it does not. */
	TFunction<FString(const TMap<FName, int32>&)> CapacityFailure;

	/** Salvage a counter buys but does not stock. */
	static bool BuysAsSalvage(const FAshfallItemSpec* Item);
	/** Common or uncommon crafting parts stocked under Buy parts. */
	static bool SellsAsPart(const FAshfallItemSpec* Item);

	bool BuyPart(FName Id, int32 Count, FString& OutMessage, const FString& Vendor = TEXT("Mira"), int32 UnitPriceOverride = -1);
	/** Check a proposed pack transaction without changing balances. */
	bool CanApply(const TArray<FChange>& Changes, int32 CreditDelta, FString& OutReason) const;
	/** Validate all deltas against one snapshot, then commit once. Duplicate ids are summed. */
	bool TryApply(const TArray<FChange>& Changes, int32 CreditDelta, FString& OutReason);
	/** Adds found items and credits in one step; nothing changes if either would overflow. */
	bool Grant(FName Id, int32 InQuantity, int32 InCredits, FString& OutMessage);
	/** Developer adjustments (not trades: no counters change). */
	bool Remove(FName Id, int32 InQuantity, FString& OutMessage);
	bool RemoveCredits(int32 Amount, FString& OutMessage);
	bool Trade(FName Id, bool bBuy, FString& OutMessage, const FString& Vendor = TEXT("Mira"), int32 UnitPriceOverride = -1);
	/** One atomic sale of several units. */
	bool Sell(FName Id, int32 Count, FString& OutMessage, int32 UnitPriceOverride = -1);
	/** Save-game restore: unknown ids are ignored; quantities are clamped to caps. */
	void Restore(int32 InCredits, int32 InPurchases, int32 InSales, const TArray<FChange>& InCarried);
	/** Items with a positive quantity, in catalog order. */
	TArray<FChange> Carried() const;

private:
	bool Validate(const TArray<FChange>& Changes, int32 CreditDelta, TMap<FName, int32>& OutNext, int32& OutCredits, FString& OutReason) const;

	TMap<FName, FAshfallItemSpec> Items;
	TMap<FName, int32> Quantities;
	TArray<FName> Order;
	int32 Credits = 0;
	int32 Purchases = 0;
	int32 Sales = 0;
};
