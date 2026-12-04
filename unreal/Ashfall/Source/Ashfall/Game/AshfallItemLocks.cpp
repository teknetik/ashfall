#include "Game/AshfallItemLocks.h"

TArray<FName> FAshfallItemLocks::Ids() const
{
	TArray<FName> Out = Locked.Array();
	Out.Sort([](const FName& A, const FName& B) { return A.ToString().Compare(B.ToString(), ESearchCase::CaseSensitive) < 0; });
	return Out;
}

bool FAshfallItemLocks::Set(FName Id, bool bOn)
{
	if (Id.IsNone())
	{
		return false;
	}
	bool bChanged;
	if (bOn)
	{
		bool bAlready = false;
		Locked.Add(Id, &bAlready);
		bChanged = !bAlready;
	}
	else
	{
		bChanged = Locked.Remove(Id) > 0;
	}
	if (bChanged)
	{
		Changed.Broadcast();
	}
	return bChanged;
}

bool FAshfallItemLocks::Toggle(FName Id)
{
	if (Id.IsNone())
	{
		return false;
	}
	const bool bOn = !IsLocked(Id);
	Set(Id, bOn);
	return bOn;
}

TArray<FName> FAshfallItemLocks::Restore(const TArray<FName>& InIds, TFunction<bool(FName)> Known)
{
	Locked.Reset();
	TArray<FName> Skipped;
	for (const FName& Id : InIds)
	{
		if (Id.IsNone())
		{
			continue;
		}
		if (Known && !Known(Id))
		{
			Skipped.Add(Id);
			continue;
		}
		Locked.Add(Id);
	}
	Changed.Broadcast();
	return Skipped;
}
