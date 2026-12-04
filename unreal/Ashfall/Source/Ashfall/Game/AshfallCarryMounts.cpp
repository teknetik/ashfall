#include "Game/AshfallCarryMounts.h"

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallHotbarModel.h"

TFunction<bool(const FString&)> FAshfallCarryMounts::SlotSetDown;

namespace AshfallCarry
{
	struct FDemand
	{
		FString Key;
		FName ItemId;
	};

	static FString Join(const TArray<FString>& Parts)
	{
		if (Parts.Num() == 0)
		{
			return TEXT("nothing");
		}
		if (Parts.Num() == 1)
		{
			return Parts[0];
		}
		TArray<FString> Head = Parts;
		const FString Last = Head.Pop();
		return FString::Join(Head, TEXT(", ")) + TEXT(" or ") + Last;
	}

	static TArray<FString> Types(const FAshfallCharacterCatalog* Data, FName ItemId)
	{
		TArray<FString> Out;
		const FAshfallCharacterCarryItem* Row = Data ? Data->CarryItem(ItemId) : nullptr;
		if (Row)
		{
			for (const FString& T : Row->Mounts)
			{
				if (!T.IsEmpty() && !Out.ContainsByPredicate([&T](const FString& X) { return X.Equals(T, ESearchCase::CaseSensitive); }))
				{
					Out.Add(T);
				}
			}
		}
		return Out;
	}

	static bool Accepts(const FAshfallCharacterCatalog* Data, FName ItemId, const FString& Type)
	{
		const FAshfallCharacterCarryItem* Row = Data ? Data->CarryItem(ItemId) : nullptr;
		return Row && Row->Mounts.ContainsByPredicate([&Type](const FString& X) { return X.Equals(Type, ESearchCase::CaseSensitive); });
	}

	/** Kuhn's augmenting path: earlier demands stay matched whatever happens, which keeps the priority order. */
	static bool Augment(const FAshfallCharacterCatalog* Data, const TArray<FDemand>& Demands, const TArray<FAshfallCarryMount>& Mounts, TArray<int32>& Owner, int32 D, TArray<bool>& Seen)
	{
		for (int32 M = 0; M < Mounts.Num(); ++M)
		{
			if (Seen[M] || !Accepts(Data, Demands[D].ItemId, Mounts[M].Type))
			{
				continue;
			}
			Seen[M] = true;
			if (Owner[M] < 0 || Augment(Data, Demands, Mounts, Owner, Owner[M], Seen))
			{
				Owner[M] = D;
				return true;
			}
		}
		return false;
	}

	static FAshfallCarryReport Match(const FAshfallCharacterModel* Character, const TArray<FDemand>& Demands, TFunction<bool(const FString&)> ExcludedSlot)
	{
		FAshfallCarryReport Report;
		Report.Mounts = FAshfallCarryMounts::Collect(Character, ExcludedSlot);
		const FAshfallCharacterCatalog* Data = Character ? &Character->Data() : nullptr;
		TArray<int32> Owner;
		Owner.Init(-1, Report.Mounts.Num());
		for (int32 D = 0; D < Demands.Num(); ++D)
		{
			if (!FAshfallCarryMounts::NeedsMount(Data, Demands[D].ItemId))
			{
				continue;
			}
			TArray<bool> Seen;
			Seen.Init(false, Report.Mounts.Num());
			if (!Augment(Data, Demands, Report.Mounts, Owner, D, Seen))
			{
				Report.Unmet.Add(Demands[D].Key);
			}
		}
		for (int32 M = 0; M < Owner.Num(); ++M)
		{
			if (Owner[M] >= 0)
			{
				Report.HeldIndex.Add(Demands[Owner[M]].Key, M);
			}
		}
		return Report;
	}
}

FString FAshfallCarryMount::ToString() const
{
	return FString::Printf(TEXT("%s (%s on %s%s)"), *Type, *SourceItem.ToString(), *SourceSlot, SocketIndex >= 0 ? *(TEXT(":") + FString::FromInt(SocketIndex)) : TEXT(""));
}

const FAshfallCarryMount* FAshfallCarryReport::Held(const FString& Key) const
{
	const int32* Index = HeldIndex.Find(Key);
	return Index && Mounts.IsValidIndex(*Index) ? &Mounts[*Index] : nullptr;
}

TArray<FAshfallCarryMount> FAshfallCarryReport::Free() const
{
	TArray<FAshfallCarryMount> Out;
	for (int32 M = 0; M < Mounts.Num(); ++M)
	{
		bool bHeld = false;
		for (const TPair<FString, int32>& Pair : HeldIndex)
		{
			bHeld |= Pair.Value == M;
		}
		if (!bHeld)
		{
			Out.Add(Mounts[M]);
		}
	}
	return Out;
}

FString FAshfallCarryMounts::Name(const FString& Type)
{
	static const TMap<FString, FString> Labels = { { TEXT("holster"), TEXT("holster") }, { TEXT("long_gun"), TEXT("rifle sling or pack scabbard") },
		{ TEXT("med_small"), TEXT("med pouch") }, { TEXT("med_large"), TEXT("IFAK pouch") }, { TEXT("nano_small"), TEXT("cell pouch") },
		{ TEXT("nano_large"), TEXT("mag pouch") }, { TEXT("water"), TEXT("canteen pouch") }, { TEXT("food"), TEXT("ration pouch") } };
	for (const TPair<FString, FString>& Pair : Labels)
	{
		if (Pair.Key.Equals(Type, ESearchCase::CaseSensitive))
		{
			return Pair.Value;
		}
	}
	return (Type.IsEmpty() ? FString(TEXT("mount")) : Type).Replace(TEXT("_"), TEXT(" "));
}

FString FAshfallCarryMounts::Label(const FString& Type)
{
	const FString N = Name(Type);
	const TCHAR First = FChar::ToUpper(N[0]);
	const bool bVowel = FString(TEXT("AEIOU")).Contains(FString(1, &First), ESearchCase::CaseSensitive) && !N.StartsWith(TEXT("U"), ESearchCase::CaseSensitive);
	return (bVowel ? TEXT("an ") : TEXT("a ")) + N;
}

FString FAshfallCarryMounts::Needs(const FAshfallCharacterCatalog& Data, FName ItemId)
{
	TArray<FString> Parts;
	for (const FString& T : AshfallCarry::Types(&Data, ItemId))
	{
		Parts.Add(Label(T));
	}
	return AshfallCarry::Join(Parts);
}

bool FAshfallCarryMounts::NeedsMount(const FAshfallCharacterCatalog* Data, FName ItemId)
{
	const FAshfallCharacterCarryItem* Row = Data ? Data->CarryItem(ItemId) : nullptr;
	return Row && Row->Mounts.ContainsByPredicate([](const FString& T) { return !T.IsEmpty(); });
}

TArray<FAshfallCarryMount> FAshfallCarryMounts::Collect(const FAshfallCharacterModel* Character, TFunction<bool(const FString&)> ExcludedSlot)
{
	TArray<FAshfallCarryMount> List;
	if (!Character)
	{
		return List;
	}
	const TFunction<bool(const FString&)>& Down = ExcludedSlot ? ExcludedSlot : SlotSetDown;
	for (const FAshfallCharacterSlot& Slot : Character->Data().Slots)
	{
		if (Down && Down(Slot.Id))
		{
			continue;
		}
		const FName Id = Character->Equipped(Slot.Id);
		if (Id.IsNone())
		{
			continue;
		}
		if (const FAshfallCharacterEquipment* Item = Character->Equipment(Id))
		{
			for (const FAshfallCharacterCarryMount& M : Item->CarryMounts)
			{
				if (!M.Type.IsEmpty())
				{
					for (int32 I = 0; I < FMath::Max(1, M.Count); ++I)
					{
						List.Add({ M.Type, Slot.Id, Id, -1 });
					}
				}
			}
		}
	}
	TArray<FAshfallCharacterModificationEntry> Installed = Character->InstalledModifications();
	Installed.Sort([](const FAshfallCharacterModificationEntry& A, const FAshfallCharacterModificationEntry& B)
	{
		const int32 Order = A.Slot.Compare(B.Slot, ESearchCase::CaseSensitive);
		return Order != 0 ? Order < 0 : A.SocketIndex < B.SocketIndex;
	});
	for (const FAshfallCharacterModificationEntry& E : Installed)
	{
		if (Down && Down(E.Slot))
		{
			continue;
		}
		if (const FAshfallCharacterModification* Module = Character->Modification(E.ItemId))
		{
			for (const FAshfallCharacterCarryMount& M : Module->CarryMounts)
			{
				if (!M.Type.IsEmpty())
				{
					for (int32 I = 0; I < FMath::Max(1, M.Count); ++I)
					{
						List.Add({ M.Type, E.Slot, E.ItemId, E.SocketIndex });
					}
				}
			}
		}
	}
	return List;
}

FAshfallCarryReport FAshfallCarryMounts::Evaluate(const FAshfallCharacterModel* Character, TFunction<FName(int32)> HotbarItem, TFunction<bool(const FString&)> ExcludedSlot)
{
	TArray<AshfallCarry::FDemand> Demands;
	if (Character)
	{
		for (const TCHAR* W : { TEXT("secondary"), TEXT("primary") })
		{
			const FName Id = Character->Equipped(W);
			if (!Id.IsNone())
			{
				Demands.Add({ W, Id });
			}
		}
	}
	if (HotbarItem)
	{
		for (int32 S = FAshfallHotbarModel::FirstItemSlot; S <= FAshfallHotbarModel::Slots; ++S)
		{
			const FName Id = HotbarItem(S);
			if (!Id.IsNone())
			{
				Demands.Add({ FAshfallCarryReport::HotbarKey(S), Id });
			}
		}
	}
	return AshfallCarry::Match(Character, Demands, ExcludedSlot);
}

bool FAshfallCarryMounts::CanAssign(const FAshfallCharacterModel* Character, TFunction<FName(int32)> HotbarItem, int32 Slot, FName ItemId, FString& OutReason)
{
	OutReason = TEXT("ok");
	if (!Character || !NeedsMount(&Character->Data(), ItemId))
	{
		return true;
	}
	auto Next = [&HotbarItem, Slot, ItemId](int32 S) -> FName
	{
		if (S == Slot)
		{
			return ItemId;
		}
		const FName Current = HotbarItem ? HotbarItem(S) : NAME_None;
		return Current == ItemId ? NAME_None : Current;
	};
	const FAshfallCarryReport Report = Evaluate(Character, Next);
	if (Report.HotbarReady(Slot))
	{
		return true;
	}
	const FAshfallCharacterCatalog& Data = Character->Data();
	const bool bWorn = Report.Mounts.ContainsByPredicate([&Data, ItemId](const FAshfallCarryMount& M) { return AshfallCarry::Accepts(&Data, ItemId, M.Type); });
	if (bWorn)
	{
		TArray<FString> Names;
		for (const FString& T : AshfallCarry::Types(&Data, ItemId))
		{
			Names.Add(Name(T));
		}
		OutReason = FString::Printf(TEXT("Every %s you wear already holds something on the hotbar."), *AshfallCarry::Join(Names));
	}
	else
	{
		OutReason = FString::Printf(TEXT("You need %s to carry that ready to use."), *Needs(Data, ItemId));
	}
	return false;
}
