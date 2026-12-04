#include "Game/AshfallStashModel.h"

#include "Game/AshfallShopModel.h"

int32 FAshfallStashModel::Quantity(FName Id) const
{
	if (Id.IsNone()) return 0;
	const int32* Found = Items.Find(Id);
	return Found ? *Found : 0;
}

TArray<TPair<FName, int32>> FAshfallStashModel::Stored() const
{
	TArray<TPair<FName, int32>> Out;
	for (const TPair<FName, int32>& Pair : Items)
	{
		if (Pair.Value > 0) Out.Add(Pair);
	}
	Out.Sort([](const TPair<FName, int32>& A, const TPair<FName, int32>& B)
	{
		return A.Key.ToString().Compare(B.Key.ToString(), ESearchCase::CaseSensitive) < 0;
	});
	return Out;
}

int32 FAshfallStashModel::SlotsUsed() const
{
	int32 N = 0;
	for (const TPair<FName, int32>& Pair : Items) if (Pair.Value > 0) ++N;
	return N;
}

int32 FAshfallStashModel::TotalItems() const
{
	int64 Sum = 0;
	for (const TPair<FName, int32>& Pair : Items) Sum += Pair.Value;
	return int32(FMath::Min<int64>(Sum, MAX_int32));
}

bool FAshfallStashModel::Store(FAshfallShopModel& Pack, FName Id, int32 Count, FString& OutReason)
{
	if (Id.IsNone() || Count < 1) { OutReason = TEXT("bad_count"); return false; }
	const int32 Current = Quantity(Id);
	if (Count > MAX_int32 - Current) { OutReason = TEXT("bad_count"); return false; }
	if (Pack.Quantity(Id) < Count) { OutReason = TEXT("not_carried"); return false; }
	if (Current == 0 && SlotsUsed() >= SlotCapacity) { OutReason = TEXT("locker_full"); return false; }
	if (!Pack.TryApply({ FAshfallShopModel::FChange(Id, -Count) }, 0, OutReason)) return false;
	Items.Add(Id, Current + Count);
	OutReason = TEXT("ok");
	Changed.Broadcast();
	return true;
}

bool FAshfallStashModel::Take(FAshfallShopModel& Pack, FName Id, int32 Count, FString& OutReason)
{
	if (Id.IsNone() || Count < 1) { OutReason = TEXT("bad_count"); return false; }
	if (Quantity(Id) < Count) { OutReason = TEXT("not_stored"); return false; }
	if (!Pack.TryApply({ FAshfallShopModel::FChange(Id, Count) }, 0, OutReason)) return false;
	const int32 Left = Quantity(Id) - Count;
	if (Left > 0) Items.Add(Id, Left); else Items.Remove(Id);
	OutReason = TEXT("ok");
	Changed.Broadcast();
	return true;
}

bool FAshfallStashModel::Consume(FName Id, int32 Count)
{
	if (Id.IsNone() || Count < 1 || Quantity(Id) < Count) return false;
	const int32 Left = Quantity(Id) - Count;
	if (Left > 0) Items.Add(Id, Left); else Items.Remove(Id);
	Changed.Broadcast();
	return true;
}

int32 FAshfallStashModel::TakeableCount(const FAshfallShopModel& Pack, FName Id) const
{
	const int32 StoredCount = Quantity(Id);
	if (StoredCount < 1) return 0;
	int32 Low = 0, High = FMath::Min(StoredCount, Pack.Room(Id));
	// Capacity (weight, slots) is a monotone limit: binary search the largest accepted count.
	while (Low < High)
	{
		const int32 Mid = int32((int64(Low) + High + 1) / 2);
		FString Ignored;
		if (Pack.CanApply({ FAshfallShopModel::FChange(Id, Mid) }, 0, Ignored)) Low = Mid; else High = Mid - 1;
	}
	return Low;
}

TArray<FAshfallItemStack> FAshfallStashModel::Capture() const
{
	TArray<FAshfallItemStack> Out;
	for (const TPair<FName, int32>& Pair : Stored()) Out.Emplace(Pair.Key, Pair.Value);
	return Out;
}

TArray<FName> FAshfallStashModel::Restore(const TArray<FAshfallItemStack>& Stacks, TFunctionRef<bool(FName)> Known)
{
	Items.Reset();
	TArray<FName> Skipped;
	for (const FAshfallItemStack& Stack : Stacks)
	{
		if (Stack.ItemId.IsNone() || Stack.Quantity < 1) continue;
		if (!Known(Stack.ItemId)) { Skipped.Add(Stack.ItemId); continue; }
		const int64 Sum = int64(Quantity(Stack.ItemId)) + Stack.Quantity;
		Items.Add(Stack.ItemId, int32(FMath::Min<int64>(Sum, MAX_int32)));
	}
	Changed.Broadcast();
	return Skipped;
}

void FAshfallStashModel::Restore(const TArray<FAshfallItemStack>& Stacks)
{
	Restore(Stacks, [](FName) { return true; });
}
