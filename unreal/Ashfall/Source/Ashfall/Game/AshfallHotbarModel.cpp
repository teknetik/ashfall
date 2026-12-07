#include "Game/AshfallHotbarModel.h"

#include "Game/AshfallJson.h"

namespace AshfallHotbar
{
	static FAshfallHotbarEntry Create(int32 Slot, FName ItemId, const FString& ProgramId, EAshfallHotbarBindingKind Kind)
	{
		FAshfallHotbarEntry E;
		E.Slot = Slot;
		E.Kind = Kind;
		if (Kind == EAshfallHotbarBindingKind::Item)
		{
			E.ItemId = ItemId;
		}
		else
		{
			E.ProgramId = ProgramId;
		}
		return E;
	}
}

TSharedRef<FJsonObject> FAshfallHotbarEntry::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetNumberField(TEXT("slot"), Slot);
	O->SetStringField(TEXT("kind"), Kind == EAshfallHotbarBindingKind::Program ? TEXT("Program") : TEXT("Item"));
	O->SetStringField(TEXT("itemId"), ItemId.IsNone() ? FString() : ItemId.ToString());
	O->SetStringField(TEXT("programId"), ProgramId);
	return O;
}

FAshfallHotbarEntry FAshfallHotbarEntry::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	FAshfallHotbarEntry E;
	if (!Object.IsValid())
	{
		return E;
	}
	E.Slot = AshfallJson::GetInt(Object, TEXT("slot"));
	const TSharedPtr<FJsonValue> Kind = Object->TryGetField(TEXT("kind"));
	if (Kind.IsValid())
	{
		E.Kind = (Kind->Type == EJson::Number ? int32(Kind->AsNumber()) == 1 : Kind->AsString().Equals(TEXT("Program"), ESearchCase::CaseSensitive))
			? EAshfallHotbarBindingKind::Program : EAshfallHotbarBindingKind::Item;
	}
	const FString Item = AshfallJson::GetString(Object, TEXT("itemId"));
	E.ItemId = Item.IsEmpty() ? NAME_None : FName(*Item);
	E.ProgramId = AshfallJson::GetString(Object, TEXT("programId"));
	return E;
}

const TArray<TPair<int32, FName>>& FAshfallHotbarModel::Defaults()
{
	static const TArray<TPair<int32, FName>> Values = { TPair<int32, FName>(3, FName(TEXT("medkit"))), TPair<int32, FName>(4, FName(TEXT("nano_cell"))) };
	return Values;
}

const TArray<TPair<int32, FString>>& FAshfallHotbarModel::DefaultPrograms()
{
	static const TArray<TPair<int32, FString>> Values = {
		TPair<int32, FString>(8, FString(TEXT("nano_aegis"))),
		TPair<int32, FString>(9, FString(TEXT("nano_mend"))),
		TPair<int32, FString>(10, FString(TEXT("nano_snare")))
	};
	return Values;
}

FAshfallHotbarModel::FAshfallHotbarModel(TFunction<bool(FName)> InUsable, TFunction<bool(const FString&)> InKnownProgram)
	: Usable(MoveTemp(InUsable)), KnownProgram(MoveTemp(InKnownProgram))
{
	ResetToDefaults();
}

FString FAshfallHotbarModel::Key(int32 Slot)
{
	return Slot == Slots ? FString(TEXT("0")) : FString::FromInt(Slot);
}

FString FAshfallHotbarModel::WeaponSlot(int32 Slot)
{
	return Slot == 1 ? FString(TEXT("primary")) : Slot == 2 ? FString(TEXT("secondary")) : FString();
}

FName FAshfallHotbarModel::Item(int32 Slot) const
{
	return IsItemSlot(Slot) && Entries[Slot].IsSet() ? Entries[Slot]->ItemId : NAME_None;
}

FString FAshfallHotbarModel::Program(int32 Slot) const
{
	return IsItemSlot(Slot) && Entries[Slot].IsSet() ? Entries[Slot]->ProgramId : FString();
}

FString FAshfallHotbarModel::BindingId(int32 Slot) const
{
	const FName Id = Item(Slot);
	return Id.IsNone() ? Program(Slot) : Id.ToString();
}

bool FAshfallHotbarModel::Occupied(int32 Slot) const
{
	return IsItemSlot(Slot) && Entries[Slot].IsSet();
}

int32 FAshfallHotbarModel::FindItem(FName Id) const
{
	if (Id.IsNone())
	{
		return 0;
	}
	for (int32 I = FirstItemSlot; I <= Slots; ++I)
	{
		if (Item(I) == Id)
		{
			return I;
		}
	}
	return 0;
}

int32 FAshfallHotbarModel::SlotOf(FName ItemId) const
{
	return FindItem(ItemId);
}

int32 FAshfallHotbarModel::SlotOfProgram(const FString& ProgramId) const
{
	if (ProgramId.IsEmpty())
	{
		return 0;
	}
	for (int32 I = FirstItemSlot; I <= Slots; ++I)
	{
		if (Program(I).Equals(ProgramId, ESearchCase::CaseSensitive))
		{
			return I;
		}
	}
	return 0;
}

bool FAshfallHotbarModel::CanHold(FName ItemId) const
{
	return !ItemId.IsNone() && (!Usable || Usable(ItemId));
}

bool FAshfallHotbarModel::CanHoldProgram(const FString& Id) const
{
	return !Id.IsEmpty() && KnownProgram && KnownProgram(Id);
}

bool FAshfallHotbarModel::Assign(int32 Slot, FName ItemId, FString& OutReason)
{
	if (IsWeaponSlot(Slot))
	{
		OutReason = TEXT("weapon_slot");
		return false;
	}
	if (!IsItemSlot(Slot))
	{
		OutReason = TEXT("bad_slot");
		return false;
	}
	if (!CanHold(ItemId))
	{
		OutReason = TEXT("not_usable");
		return false;
	}
	const int32 Previous = FindItem(ItemId);
	OutReason = TEXT("ok");
	if (Previous == Slot)
	{
		return true;
	}
	if (Previous > 0)
	{
		Entries[Previous].Reset();
	}
	Entries[Slot] = AshfallHotbar::Create(Slot, ItemId, FString(), EAshfallHotbarBindingKind::Item);
	Changed.Broadcast();
	return true;
}

bool FAshfallHotbarModel::AssignProgram(int32 Slot, const FString& ProgramId, FString& OutReason)
{
	if (IsWeaponSlot(Slot))
	{
		OutReason = TEXT("weapon_slot");
		return false;
	}
	if (!IsItemSlot(Slot))
	{
		OutReason = TEXT("bad_slot");
		return false;
	}
	if (!CanHoldProgram(ProgramId))
	{
		OutReason = TEXT("not_usable");
		return false;
	}
	const int32 Previous = SlotOfProgram(ProgramId);
	OutReason = TEXT("ok");
	if (Previous == Slot)
	{
		return true;
	}
	if (Previous > 0)
	{
		Entries[Previous].Reset();
	}
	Entries[Slot] = AshfallHotbar::Create(Slot, NAME_None, ProgramId, EAshfallHotbarBindingKind::Program);
	Changed.Broadcast();
	return true;
}

bool FAshfallHotbarModel::Clear(int32 Slot)
{
	if (!Occupied(Slot))
	{
		return false;
	}
	Entries[Slot].Reset();
	Changed.Broadcast();
	return true;
}

bool FAshfallHotbarModel::Swap(int32 A, int32 B)
{
	if (!IsItemSlot(A) || !IsItemSlot(B) || A == B)
	{
		return false;
	}
	::Swap(Entries[A], Entries[B]);
	Changed.Broadcast();
	return true;
}

void FAshfallHotbarModel::ResetToDefaults()
{
	for (TOptional<FAshfallHotbarEntry>& E : Entries)
	{
		E.Reset();
	}
	for (const TPair<int32, FName>& D : Defaults())
	{
		if (CanHold(D.Value))
		{
			Entries[D.Key] = AshfallHotbar::Create(D.Key, D.Value, FString(), EAshfallHotbarBindingKind::Item);
		}
	}
	for (const TPair<int32, FString>& P : DefaultPrograms())
	{
		if (IsItemSlot(P.Key) && !Occupied(P.Key) && CanHoldProgram(P.Value))
		{
			Entries[P.Key] = AshfallHotbar::Create(P.Key, NAME_None, P.Value, EAshfallHotbarBindingKind::Program);
		}
	}
	Changed.Broadcast();
}

TArray<FAshfallHotbarEntry> FAshfallHotbarModel::Capture() const
{
	TArray<FAshfallHotbarEntry> Out;
	for (int32 I = FirstItemSlot; I <= Slots; ++I)
	{
		if (Occupied(I))
		{
			Out.Add(AshfallHotbar::Create(I, Entries[I]->ItemId, Entries[I]->ProgramId, Entries[I]->Kind));
		}
	}
	return Out;
}

void FAshfallHotbarModel::Restore(const TArray<FAshfallHotbarEntry>* InEntries)
{
	if (!InEntries)
	{
		ResetToDefaults();
		return;
	}
	for (TOptional<FAshfallHotbarEntry>& E : Entries)
	{
		E.Reset();
	}
	for (const FAshfallHotbarEntry& E : *InEntries)
	{
		if (!IsItemSlot(E.Slot) || Occupied(E.Slot))
		{
			continue;
		}
		if (E.Kind == EAshfallHotbarBindingKind::Item && CanHold(E.ItemId) && SlotOf(E.ItemId) == 0)
		{
			Entries[E.Slot] = AshfallHotbar::Create(E.Slot, E.ItemId, FString(), E.Kind);
		}
		else if (E.Kind == EAshfallHotbarBindingKind::Program && !E.ProgramId.IsEmpty() && SlotOfProgram(E.ProgramId) == 0)
		{
			Entries[E.Slot] = AshfallHotbar::Create(E.Slot, NAME_None, E.ProgramId, E.Kind);
		}
	}
	Changed.Broadcast();
}
