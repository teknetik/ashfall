// "A Load for Freight" receipts (Unity KaraveenVehicles/KaraveenCargoProgress.cs). Durable state is ordinary story flags,
// so saves need no schema: loaded flags are historical; delivering adds a delivered flag instead of erasing the load.
// Plain C++ over a flag set the caller owns (the session's flags).
#pragma once

#include "CoreMinimal.h"

class ASHFALL_API FAshfallCargoProgress
{
public:
	static constexpr int32 CrateCount = 3;
	static const FString Prefix;
	static const FString AcceptedFlag;
	static const FString PaidFlag;
	static const FString CancelledFlag;

	/** Over a plain set (tests, C# HashSet): Record adds (or calls InRecord), erasing removes. */
	explicit FAshfallCargoProgress(TSet<FString>& InFlags, TFunction<void(const FString&)> InRecord = nullptr);
	/** Over any flag store (the session: HasFlag / SetFlag / ClearFlag). */
	FAshfallCargoProgress(TFunction<bool(const FString&)> InHas, TFunction<void(const FString&)> InRecord, TFunction<void(const FString&)> InErase);

	bool Accepted() const { return Paid() || Has(AcceptedFlag); }
	bool Paid() const { return Has(PaidFlag); }
	bool Active() const { return Accepted() && !Paid(); }
	bool LoadedEver(int32 Index) const;
	bool Delivered(int32 Index) const;
	bool OnVehicle(int32 Index) const { return LoadedEver(Index) && !Delivered(Index); }
	int32 LoadedCount() const;
	int32 DeliveredCount() const;
	bool AllLoaded() const;
	bool ReadyToPay() const { return Accepted() && !Paid() && DeliveredCount() == CrateCount; }
	FString Signature() const;

	static bool Valid(int32 Index) { return Index >= 0 && Index < CrateCount; }
	static FString LoadedFlag(int32 Index);
	static FString DeliveredFlag(int32 Index);

	bool TryAccept();
	bool TryLoad(int32 Index);
	bool TryUnload(int32 Index);
	/** Pay must commit the money atomically; a failed payment leaves the receipt claimable. */
	bool TryPay(TFunctionRef<bool()> Pay);
	bool TryCancel();

private:
	TFunction<bool(const FString&)> Has;
	TFunction<void(const FString&)> Record;
	TFunction<void(const FString&)> Erase;
};
