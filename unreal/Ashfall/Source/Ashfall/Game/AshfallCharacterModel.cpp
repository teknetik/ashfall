#include "Game/AshfallCharacterModel.h"

#include "Game/AshfallJson.h"
#include "Game/AshfallShopModel.h"

namespace AshfallCharacter
{
	using AshfallJson::Same;

	static bool Contains(const TArray<FString>& List, const FString& Value)
	{
		return List.ContainsByPredicate([&Value](const FString& X) { return Same(X, Value); });
	}

	/** Ordinal key order (C# StringComparer.Ordinal). */
	template <typename V>
	static TArray<TPair<FString, V>> Sorted(const TMap<FString, V>& Map)
	{
		TArray<TPair<FString, V>> Out;
		for (const TPair<FString, V>& Pair : Map)
		{
			Out.Add(Pair);
		}
		Out.Sort([](const TPair<FString, V>& A, const TPair<FString, V>& B) { return A.Key.Compare(B.Key, ESearchCase::CaseSensitive) < 0; });
		return Out;
	}

	/** C# "{x:0.#}" (invariant culture). */
	static FString ZeroHash(float Value)
	{
		const double Rounded = FMath::RoundHalfFromZero(double(Value) * 10.0) / 10.0;
		FString Text = FString::Printf(TEXT("%.1f"), Rounded);
		if (Text.EndsWith(TEXT(".0")))
		{
			Text.LeftChopInline(2);
		}
		if (Text == TEXT("-0"))
		{
			Text = TEXT("0");
		}
		return Text;
	}

	static bool StartsWithOrdinal(const FString& Text, const FString& Prefix)
	{
		return Text.StartsWith(Prefix, ESearchCase::CaseSensitive);
	}

	static const TArray<FAshfallCharacterModificationSocket>& ImplantSockets()
	{
		static const TArray<FAshfallCharacterModificationSocket> Sockets = {
			{ TEXT("augmentation_1"), TEXT("Core (Shining)"), TEXT("implant_core") },
			{ TEXT("augmentation_2"), TEXT("Boost (Bright)"), TEXT("implant_boost") },
			{ TEXT("augmentation_3"), TEXT("Tune (Faded)"), TEXT("implant_tune") } };
		return Sockets;
	}

	static void AddStat(FAshfallCharacterModel::FStats& Result, const TArray<FAshfallCharacterModifier>& Mods, const FString& Id, float Basis, float Progression,
		const TArray<FAshfallCharacterDependency>* Dependencies, float Minimum, float Maximum)
	{
		FAshfallCharacterStatBreakdown Value;
		Value.BaseValue = Basis;
		Value.Progression = Progression;
		if (Dependencies)
		{
			for (const FAshfallCharacterDependency& D : *Dependencies)
			{
				if (const FAshfallCharacterStatBreakdown* Source = Result.Find(D.Stat))
				{
					Value.Dependencies += Source->FinalValue * D.Factor;
				}
			}
		}
		for (const FAshfallCharacterModifier& M : Mods)
		{
			if (Same(M.Stat, Id))
			{
				Value.Flat += M.Flat;
				Value.Percent += M.Percent;
			}
		}
		Value.FinalValue = FMath::Clamp((Value.BaseValue + Value.Progression + Value.Dependencies + Value.Flat) * FMath::Max(0.f, 1.f + Value.Percent), Minimum,
			FMath::Max(Minimum, Maximum));
		Result.Add(Id, Value);
	}
}

using namespace AshfallCharacter;

// ------------------------------------------------------------------ state JSON

TSharedRef<FJsonObject> FAshfallCharacterState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetNumberField(TEXT("version"), Version);
	O->SetNumberField(TEXT("level"), Level);
	O->SetNumberField(TEXT("experience"), Experience);
	O->SetNumberField(TEXT("attributePoints"), AttributePoints);
	O->SetNumberField(TEXT("skillPoints"), SkillPoints);
	auto Counts = [](const TArray<FAshfallCountEntry>& List)
	{
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FAshfallCountEntry& E : List)
		{
			TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
			Row->SetStringField(TEXT("id"), E.Id);
			Row->SetNumberField(TEXT("count"), E.Count);
			Out.Add(MakeShared<FJsonValueObject>(Row));
		}
		return Out;
	};
	O->SetArrayField(TEXT("attributes"), Counts(Attributes));
	O->SetArrayField(TEXT("skills"), Counts(Skills));
	O->SetArrayField(TEXT("useProgress"), Counts(UseProgress));
	TArray<TSharedPtr<FJsonValue>> EquippedRows;
	for (const FAshfallSlotEntry& E : Equipped)
	{
		TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("slot"), E.Slot);
		Row->SetStringField(TEXT("itemId"), E.ItemId.IsNone() ? FString() : E.ItemId.ToString());
		Row->SetStringField(TEXT("quality"), E.Quality);
		EquippedRows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("equipped"), EquippedRows);
	TArray<TSharedPtr<FJsonValue>> ModRows;
	for (const FAshfallCharacterModificationEntry& E : Modifications)
	{
		TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("slot"), E.Slot);
		Row->SetStringField(TEXT("itemId"), E.ItemId.IsNone() ? FString() : E.ItemId.ToString());
		Row->SetNumberField(TEXT("socketIndex"), E.SocketIndex);
		ModRows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("modifications"), ModRows);
	return O;
}

FAshfallCharacterState FAshfallCharacterState::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	using namespace AshfallJson;
	FAshfallCharacterState S;
	if (!Object.IsValid())
	{
		return S;
	}
	S.Version = GetInt(Object, TEXT("version"), CurrentVersion);
	S.Level = GetInt(Object, TEXT("level"), 1);
	S.Experience = GetInt(Object, TEXT("experience"));
	S.AttributePoints = GetInt(Object, TEXT("attributePoints"));
	S.SkillPoints = GetInt(Object, TEXT("skillPoints"));
	auto Counts = [&Object](const TCHAR* Field)
	{
		TArray<FAshfallCountEntry> Out;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			Out.Add({ GetString(Row, TEXT("id")), GetInt(Row, TEXT("count")) });
		}
		return Out;
	};
	S.Attributes = Counts(TEXT("attributes"));
	S.Skills = Counts(TEXT("skills"));
	S.UseProgress = Counts(TEXT("useProgress"));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("equipped")))
	{
		const FString Id = GetString(Row, TEXT("itemId"));
		S.Equipped.Add({ GetString(Row, TEXT("slot")), Id.IsEmpty() ? NAME_None : FName(*Id), GetString(Row, TEXT("quality")) });
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("modifications")))
	{
		const FString Id = GetString(Row, TEXT("itemId"));
		S.Modifications.Add({ GetString(Row, TEXT("slot")), Id.IsEmpty() ? NAME_None : FName(*Id), GetInt(Row, TEXT("socketIndex")) });
	}
	return S;
}

// ------------------------------------------------------------------ construction

FAshfallCharacterModel::FAshfallCharacterModel(const FAshfallCharacterCatalog& InData, FAshfallShopModel& InPack)
	: DataPtr(&InData), Pack(&InPack)
{
	Reset();
	Recalculate();
}

void FAshfallCharacterModel::HookPackCapacity()
{
	Pack->CapacityFailure = [this](const TMap<FName, int32>& Future) { return CapacityFailure(Future); };
}

void FAshfallCharacterModel::Reset()
{
	AttributesMap.Reset();
	SkillsMap.Reset();
	UseProgressMap.Reset();
	EquippedMap.Reset();
	EquippedQualityMap.Reset();
	ModificationsMap.Reset();
	Effects.Reset();
	LevelValue = 1;
	ExperienceValue = 0;
	AttributePointsValue = FMath::Max(0, Data().InitialAttributePoints);
	SkillPointsValue = FMath::Max(0, Data().InitialSkillPoints);
	for (const FAshfallCharacterAttribute& A : Data().Attributes)
	{
		if (!A.Id.IsEmpty())
		{
			AttributesMap.Add(A.Id, FMath::Max(0, A.Initial));
		}
	}
	for (const FAshfallCharacterSkill& S : Data().Skills)
	{
		if (!S.Id.IsEmpty())
		{
			SkillsMap.Add(S.Id, FMath::Max(0, S.Initial));
		}
	}
	for (const FAshfallSlotEntry& E : Data().InitialEquipment)
	{
		if (Accepts(E.ItemId, E.Slot) && Pack->Spec(E.ItemId) != nullptr)
		{
			EquippedMap.Add(E.Slot, E.ItemId);
		}
	}
	FillMissingCoreSlots();
	for (const FAshfallCharacterModificationEntry& M : Data().InitialModifications)
	{
		if (AcceptsModification(Equipped(M.Slot), M.Slot, M.SocketIndex, M.ItemId))
		{
			ModificationsMap.Add(ModificationKey(M.Slot, M.SocketIndex), M.ItemId);
		}
	}
}

bool FAshfallCharacterModel::IsCoreSlot(const FString& Slot) const
{
	return Data().Slots.ContainsByPredicate([&Slot](const FAshfallCharacterSlot& S) { return !S.CoreEquipment.IsNone() && Same(S.Id, Slot); });
}

void FAshfallCharacterModel::FillMissingCoreSlots()
{
	for (const FAshfallCharacterSlot& Core : Data().Slots)
	{
		if (!Core.CoreEquipment.IsNone() && !EquippedMap.Contains(Core.Id) && Accepts(Core.CoreEquipment, Core.Id) && Pack->Spec(Core.CoreEquipment) != nullptr)
		{
			EquippedMap.Add(Core.Id, Core.CoreEquipment);
		}
	}
}

int32 FAshfallCharacterModel::PackSlotsUsed() const
{
	return Pack->Carried().Num();
}

int32 FAshfallCharacterModel::SlotCapacity(const FStats& Values) const
{
	const FAshfallCharacterStatBreakdown* Slots = Values.Find(TEXT("packSlots"));
	return FMath::Max(1, Data().BasePackSlots + FMath::FloorToInt(Slots ? Slots->FinalValue : 0.f));
}

FString FAshfallCharacterModel::ModificationKey(const FString& Slot, int32 Index)
{
	return Slot + TEXT(":") + FString::FromInt(Index);
}

bool FAshfallCharacterModel::SplitKey(const FString& Key, FString& OutSlot, int32& OutIndex)
{
	int32 Colon = INDEX_NONE;
	if (!Key.FindLastChar(TEXT(':'), Colon))
	{
		return false;
	}
	OutSlot = Key.Left(Colon);
	const FString Tail = Key.Mid(Colon + 1);
	if (Tail.IsEmpty() || !Tail.IsNumeric())
	{
		return false;
	}
	OutIndex = FCString::Atoi(*Tail);
	return true;
}

// ------------------------------------------------------------------ components

TArray<FAshfallCharacterModificationSocket> FAshfallCharacterModel::Sockets(FName ItemId, const FString& Slot) const
{
	const FAshfallCharacterEquipment* Item = Equipment(ItemId);
	if (!Item || !Accepts(ItemId, Slot))
	{
		return {};
	}
	if (StartsWithOrdinal(Slot, TEXT("implant_")))
	{
		return ImplantSockets();
	}
	return Item->ModificationSockets;
}

TArray<FAshfallCharacterModificationSocket> FAshfallCharacterModel::ModificationSockets(const FString& EquipmentSlot) const
{
	return Sockets(Equipped(EquipmentSlot), EquipmentSlot);
}

FName FAshfallCharacterModel::InstalledModification(const FString& EquipmentSlot, int32 SocketIndex) const
{
	const FName* Id = ModificationsMap.Find(ModificationKey(EquipmentSlot, SocketIndex));
	return Id ? *Id : NAME_None;
}

bool FAshfallCharacterModel::AcceptsModification(FName HostId, const FString& Slot, int32 Index, FName ItemId) const
{
	const TArray<FAshfallCharacterModificationSocket> HostSockets = Sockets(HostId, Slot);
	const FAshfallCharacterModification* Item = Modification(ItemId);
	if (!Item || Pack->Spec(ItemId) == nullptr || Index < 0 || Index >= HostSockets.Num())
	{
		return false;
	}
	if (Item->Slots.Num() > 0 && !Contains(Item->Slots, Slot))
	{
		return false;
	}
	const FString& SocketType = HostSockets[Index].Type;
	return Contains(Item->SocketTypes, SocketType)
		|| (StartsWithOrdinal(SocketType, TEXT("implant_")) && Contains(Item->SocketTypes, TEXT("implant")));
}

bool FAshfallCharacterModel::CanInstallModification(const FString& EquipmentSlot, int32 SocketIndex, FName ItemId, FString& OutReason) const
{
	if (IsCoreSlot(EquipmentSlot) && Locked(EquipmentSlot, OutReason))
	{
		return false;
	}
	if (!AcceptsModification(Equipped(EquipmentSlot), EquipmentSlot, SocketIndex, ItemId))
	{
		OutReason = TEXT("This component is incompatible with that socket.");
		return false;
	}
	if (InstalledModification(EquipmentSlot, SocketIndex) == ItemId)
	{
		OutReason = TEXT("That component is already installed.");
		return false;
	}
	if (Pack->Quantity(ItemId) < 1)
	{
		OutReason = TEXT("This component is not in your inventory.");
		return false;
	}
	FLoadout Next = ModificationsMap;
	Next.Remove(ModificationKey(EquipmentSlot, SocketIndex));
	const FStats Values = Calculate(EquippedMap, true, &Next);
	if (!CanInstall(*Equipment(Equipped(EquipmentSlot)), EquipmentSlot, Values, OutReason))
	{
		return false;
	}
	return MeetsIn(Modification(ItemId)->Requirements, Values, OutReason);
}

bool FAshfallCharacterModel::TryInstallModification(const FString& EquipmentSlot, int32 SocketIndex, FName ItemId, FString& OutReason)
{
	if (!CanInstallModification(EquipmentSlot, SocketIndex, ItemId, OutReason))
	{
		return false;
	}
	FLoadout Next = ModificationsMap;
	const FString Key = ModificationKey(EquipmentSlot, SocketIndex);
	TArray<FChange> Changes = { FChange(ItemId, -1) };
	if (const FName* Previous = Next.Find(Key))
	{
		Changes.Add(FChange(*Previous, 1));
	}
	Next.Add(Key, ItemId);
	const FLoadout Loadout = EquippedMap;
	return Commit(Loadout, Changes, 0, OutReason, &Next);
}

bool FAshfallCharacterModel::TryRemoveModification(const FString& EquipmentSlot, int32 SocketIndex, FString& OutReason)
{
	if (IsCoreSlot(EquipmentSlot) && Locked(EquipmentSlot, OutReason))
	{
		return false;
	}
	const FName Id = InstalledModification(EquipmentSlot, SocketIndex);
	if (Id.IsNone())
	{
		OutReason = TEXT("That component socket is empty.");
		return false;
	}
	FLoadout Next = ModificationsMap;
	Next.Remove(ModificationKey(EquipmentSlot, SocketIndex));
	const FLoadout Loadout = EquippedMap;
	return Commit(Loadout, { FChange(Id, 1) }, 0, OutReason, &Next);
}

void FAshfallCharacterModel::ReturnModifications(const FString& Slot, FLoadout& Next, TArray<FChange>& Changes) const
{
	const FString Prefix = Slot + TEXT(":");
	TArray<FString> Keys;
	for (const TPair<FString, FName>& Entry : Next)
	{
		if (StartsWithOrdinal(Entry.Key, Prefix))
		{
			Keys.Add(Entry.Key);
			Changes.Add(FChange(Entry.Value, 1));
		}
	}
	for (const FString& Key : Keys)
	{
		Next.Remove(Key);
	}
}

float FAshfallCharacterModel::ModificationWeight(const FLoadout& Installed) const
{
	float Sum = 0.f;
	for (const TPair<FString, FName>& Entry : Installed)
	{
		Sum += ItemWeight(Entry.Value);
	}
	return Sum;
}

// ------------------------------------------------------------------ stats and weight

FName FAshfallCharacterModel::Equipped(const FString& Slot) const
{
	const FName* Id = EquippedMap.Find(Slot);
	return Id ? *Id : NAME_None;
}

EAshfallCraftQuality FAshfallCharacterModel::EquippedQuality(const FString& Slot) const
{
	const EAshfallCraftQuality* Q = EquippedQualityMap.Find(Slot);
	return Q ? *Q : EAshfallCraftQuality::Standard;
}

int32 FAshfallCharacterModel::BaseAttribute(const FString& Id) const
{
	const int32* Value = AttributesMap.Find(Id);
	return Value ? *Value : 0;
}

int32 FAshfallCharacterModel::TrainedSkill(const FString& Id) const
{
	const int32* Value = SkillsMap.Find(Id);
	return Value ? *Value : 0;
}

float FAshfallCharacterModel::Stat(const FString& Id) const
{
	const FAshfallCharacterStatBreakdown* Value = Calculated.Find(Id);
	return Value ? Value->FinalValue : 0.f;
}

FAshfallCharacterStatBreakdown FAshfallCharacterModel::Breakdown(const FString& Id) const
{
	const FAshfallCharacterStatBreakdown* Value = Calculated.Find(Id);
	return Value ? *Value : FAshfallCharacterStatBreakdown();
}

float FAshfallCharacterModel::ItemWeight(FName Id) const
{
	const FAshfallItemSpec* Spec = Pack->Spec(Id);
	return FMath::Max(0.f, Spec ? Spec->WeightKg : Data().Weight(Id));
}

float FAshfallCharacterModel::PackWeight() const
{
	double Sum = 0.0;
	for (const FChange& Entry : Pack->Carried())
	{
		Sum += double(ItemWeight(Entry.Key)) * Entry.Value;
	}
	return float(Sum);
}

float FAshfallCharacterModel::AttachmentWeight() const
{
	return FMath::Max(0.f, AttachmentWeightSource ? AttachmentWeightSource() : 0.f);
}

float FAshfallCharacterModel::CarryWeight() const
{
	float Equipment = 0.f;
	for (const TPair<FString, FName>& Entry : EquippedMap)
	{
		Equipment += ItemWeight(Entry.Value);
	}
	return PackWeight() + Equipment + AttachmentWeight() + ModificationWeight(ModificationsMap);
}

bool FAshfallCharacterModel::Overburdened() const
{
	return CarryWeight() > CarryCapacity() || PackWeight() > StorageCapacity() || PackSlotsUsed() > PackSlotCapacity();
}

void FAshfallCharacterModel::BindAttachmentWeight(TFunction<float()> Source)
{
	AttachmentWeightSource = MoveTemp(Source);
	Changed.Broadcast();
}

bool FAshfallCharacterModel::TryTransferAttachment(const TArray<FChange>& Changes, float AttachmentDelta, FString& OutReason)
{
	PendingAttachmentDelta = AttachmentDelta;
	const bool bOk = Pack->TryApply(Changes, 0, OutReason);
	PendingAttachmentDelta = 0.f;
	return bOk;
}

bool FAshfallCharacterModel::Accepts(FName ItemId, const FString& Slot) const
{
	if (Slot.IsEmpty() || !Data().Slots.ContainsByPredicate([&Slot](const FAshfallCharacterSlot& S) { return Same(S.Id, Slot); }))
	{
		return false;
	}
	const FAshfallCharacterEquipment* Item = Equipment(ItemId);
	return Item && Contains(Item->Slots, Slot);
}

bool FAshfallCharacterModel::Meets(const TArray<FAshfallCharacterRequirement>& Requirements, FString& OutReason) const
{
	return MeetsIn(Requirements, Calculated, OutReason);
}

bool FAshfallCharacterModel::MeetsIn(const TArray<FAshfallCharacterRequirement>& Requirements, const FStats& Values, FString& OutReason) const
{
	for (const FAshfallCharacterRequirement& R : Requirements)
	{
		const FAshfallCharacterStatBreakdown* Value = R.Stat.IsEmpty() ? nullptr : Values.Find(R.Stat);
		if (!Value || Value->FinalValue + .0001f < R.Minimum)
		{
			OutReason = FString::Printf(TEXT("Requires %s %s."), *Data().Label(R.Stat), *ZeroHash(R.Minimum));
			return false;
		}
	}
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCharacterModel::IsOperating(const FString& Slot, FString& OutReason) const
{
	const FAshfallCharacterEquipment* Item = Equipment(Equipped(Slot));
	if (!Item)
	{
		OutReason = TEXT("Empty slot.");
		return false;
	}
	return MeetsIn(Item->OperatingRequirements, Calculate(FLoadout(), false), OutReason);
}

bool FAshfallCharacterModel::CanEquip(FName ItemId, const FString& Slot, FString& OutReason) const
{
	if (Locked(Slot, OutReason))
	{
		return false;
	}
	if (!Accepts(ItemId, Slot))
	{
		OutReason = TEXT("This item is incompatible with that slot.");
		return false;
	}
	if (Equipped(Slot) == ItemId)
	{
		OutReason = TEXT("That item is already equipped.");
		return false;
	}
	if (Pack->Quantity(ItemId) < 1)
	{
		OutReason = TEXT("This item is not in your inventory.");
		return false;
	}
	return CanInstall(*Equipment(ItemId), Slot, StatsBeforeFit(Slot), OutReason);
}

FAshfallCharacterModel::FStats FAshfallCharacterModel::StatsBeforeFit(const FString& Slot) const
{
	FLoadout Next = EquippedMap;
	Next.Remove(Slot);
	return Calculate(Next);
}

bool FAshfallCharacterModel::CanInstall(const FAshfallCharacterEquipment& Item, const FString& Slot, const FStats& Values, FString& OutReason) const
{
	if (!MeetsIn(Item.Requirements, Values, OutReason))
	{
		return false;
	}
	if ((!Item.InstallationFacility.IsEmpty() && !InstallationAllowed) || (InstallationAllowed && !InstallationAllowed(Item, Slot)))
	{
		OutReason = TEXT("This installation requires access to ") + (Item.InstallationFacility.IsEmpty() ? FString(TEXT("a specialist facility.")) : Item.InstallationFacility + TEXT("."));
		return false;
	}
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCharacterModel::Locked(const FString& Slot, FString& OutReason) const
{
	OutReason = (!Slot.IsEmpty() && SlotLocked) ? SlotLocked(Slot) : FString();
	return !OutReason.IsEmpty();
}

// ------------------------------------------------------------------ equipment changes

bool FAshfallCharacterModel::TryEquip(FName ItemId, const FString& Slot, FString& OutReason)
{
	if (!CanEquip(ItemId, Slot, OutReason))
	{
		return false;
	}
	FLoadout Next = EquippedMap;
	TArray<FChange> Delta = { FChange(ItemId, -1) };
	const FName Old = Equipped(Slot);
	if (!Old.IsNone())
	{
		Delta.Add(FChange(Old, 1));
	}
	Next.Add(Slot, ItemId);
	FLoadout NextMods = ModificationsMap;
	ReturnModifications(Slot, NextMods, Delta);
	const EAshfallCraftQuality OldQ = EquippedQuality(Slot);
	const EAshfallCraftQuality Q = TakeQuality ? TakeQuality(ItemId) : EAshfallCraftQuality::Standard;
	TMap<FString, EAshfallCraftQuality> NextQ = EquippedQualityMap;
	NextQ.Remove(Slot);
	if (Q != EAshfallCraftQuality::Standard)
	{
		NextQ.Add(Slot, Q);
	}
	if (!Commit(Next, Delta, 0, OutReason, &NextMods, &NextQ))
	{
		if (ReturnQuality)
		{
			ReturnQuality(ItemId, Q);
		}
		return false;
	}
	if (!Old.IsNone() && ReturnQuality)
	{
		ReturnQuality(Old, OldQ);
	}
	return true;
}

TArray<FAshfallCharacterModificationEntry> FAshfallCharacterModel::InstalledModifications() const
{
	TArray<FAshfallCharacterModificationEntry> Out;
	for (const TPair<FString, FName>& Entry : ModificationsMap)
	{
		FAshfallCharacterModificationEntry Row;
		if (SplitKey(Entry.Key, Row.Slot, Row.SocketIndex))
		{
			Row.ItemId = Entry.Value;
			Out.Add(Row);
		}
	}
	return Out;
}

bool FAshfallCharacterModel::TryGrantModification(const FString& EquipmentSlot, int32 SocketIndex, FName ItemId, FString& OutReason)
{
	if (!AcceptsModification(Equipped(EquipmentSlot), EquipmentSlot, SocketIndex, ItemId))
	{
		OutReason = TEXT("This component is incompatible with that socket.");
		return false;
	}
	if (!InstalledModification(EquipmentSlot, SocketIndex).IsNone())
	{
		OutReason = TEXT("The socket is occupied.");
		return false;
	}
	ModificationsMap.Add(ModificationKey(EquipmentSlot, SocketIndex), ItemId);
	Recalculate();
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCharacterModel::TryGrantEquipped(FName ItemId, const FString& Slot, FString& OutReason)
{
	if (!Accepts(ItemId, Slot) || Pack->Spec(ItemId) == nullptr)
	{
		OutReason = TEXT("This reward is incompatible with that slot.");
		return false;
	}
	if (!Equipped(Slot).IsNone())
	{
		OutReason = TEXT("The reward slot is occupied.");
		return false;
	}
	if (!CanInstall(*Equipment(ItemId), Slot, Calculated, OutReason))
	{
		return false;
	}
	FLoadout Next = EquippedMap;
	Next.Add(Slot, ItemId);
	EquippedMap.Add(Slot, ItemId);
	EquippedQualityMap.Remove(Slot);
	Calculated = Calculate(Next);
	Changed.Broadcast();
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCharacterModel::TryUnequip(const FString& Slot, FString& OutReason)
{
	if (Locked(Slot, OutReason))
	{
		return false;
	}
	if (IsCoreSlot(Slot))
	{
		OutReason = TEXT("The Lattice core must stay fitted. Equip a compatible replacement instead.");
		return false;
	}
	const FName Id = Equipped(Slot);
	if (Id.IsNone())
	{
		OutReason = TEXT("That slot is empty.");
		return false;
	}
	FLoadout Next = EquippedMap;
	Next.Remove(Slot);
	TArray<FChange> Changes = { FChange(Id, 1) };
	FLoadout NextMods = ModificationsMap;
	ReturnModifications(Slot, NextMods, Changes);
	const EAshfallCraftQuality Q = EquippedQuality(Slot);
	if (!Commit(Next, Changes, 0, OutReason, &NextMods))
	{
		return false;
	}
	if (ReturnQuality)
	{
		ReturnQuality(Id, Q);
	}
	return true;
}

bool FAshfallCharacterModel::TryMove(const FString& Source, const FString& Destination, FString& OutReason)
{
	if (Locked(Source, OutReason) || Locked(Destination, OutReason))
	{
		return false;
	}
	const FName Id = Equipped(Source);
	const FName Previous = Equipped(Destination);
	if (IsCoreSlot(Source) && Previous.IsNone())
	{
		OutReason = TEXT("The Lattice core must stay fitted.");
		return false;
	}
	if (Same(Source, Destination) || Id.IsNone() || !Accepts(Id, Destination) || (!Previous.IsNone() && !Accepts(Previous, Source)))
	{
		OutReason = TEXT("These equipment slots are incompatible.");
		return false;
	}
	FLoadout Next = EquippedMap;
	Next.Remove(Source);
	Next.Remove(Destination);
	const FStats Values = Calculate(Next);
	if (!CanInstall(*Equipment(Id), Destination, Values, OutReason) || (!Previous.IsNone() && !CanInstall(*Equipment(Previous), Source, Values, OutReason)))
	{
		return false;
	}
	Next.Add(Destination, Id);
	if (!Previous.IsNone())
	{
		Next.Add(Source, Previous);
	}
	FLoadout NextMods = ModificationsMap;
	TArray<FChange> Changes;
	ReturnModifications(Source, NextMods, Changes);
	ReturnModifications(Destination, NextMods, Changes);
	Changes.Reset();
	const TPair<FString, FString> Moves[] = { TPair<FString, FString>(Source, Destination), TPair<FString, FString>(Destination, Source) };
	for (const TPair<FString, FString>& Move : Moves)
	{
		const FString Prefix = Move.Key + TEXT(":");
		for (const TPair<FString, FName>& Entry : ModificationsMap)
		{
			if (!StartsWithOrdinal(Entry.Key, Prefix))
			{
				continue;
			}
			const FString Tail = Entry.Key.Mid(Prefix.Len());
			const FName* Host = Next.Find(Move.Value);
			const int32 Index = (Tail.IsEmpty() || !Tail.IsNumeric()) ? -1 : FCString::Atoi(*Tail);
			if (Index < 0 || !Host || !AcceptsModification(*Host, Move.Value, Index, Entry.Value))
			{
				OutReason = TEXT("An installed component is incompatible with the destination slot.");
				return false;
			}
			NextMods.Add(ModificationKey(Move.Value, Index), Entry.Value);
		}
	}
	TMap<FString, EAshfallCraftQuality> NextQ = EquippedQualityMap;
	NextQ.Remove(Source);
	NextQ.Remove(Destination);
	if (const EAshfallCraftQuality* QS = EquippedQualityMap.Find(Source))
	{
		NextQ.Add(Destination, *QS);
	}
	if (!Previous.IsNone())
	{
		if (const EAshfallCraftQuality* QD = EquippedQualityMap.Find(Destination))
		{
			NextQ.Add(Source, *QD);
		}
	}
	return Commit(Next, Changes, 0, OutReason, &NextMods, &NextQ);
}

bool FAshfallCharacterModel::TryUpgradeImplant(const FString& Slot, FString& OutReason)
{
	if (IsCoreSlot(Slot) && Locked(Slot, OutReason))
	{
		return false;
	}
	const FAshfallCharacterEquipment* Current = Equipment(Equipped(Slot));
	const FAshfallCharacterEquipment* NextItem = Current ? Equipment(Current->UpgradeToItemId) : nullptr;
	if (Slot.IsEmpty() || !StartsWithOrdinal(Slot, TEXT("implant_")) || !Current || !NextItem || Pack->Spec(NextItem->ItemId) == nullptr || !Accepts(NextItem->ItemId, Slot))
	{
		OutReason = TEXT("No further implant upgrade is available.");
		return false;
	}
	if (Current->UpgradeCredits < 0 || Current->UpgradeIngredients.ContainsByPredicate([](const FAshfallCountEntry& X) { return X.Count < 1; }))
	{
		OutReason = TEXT("This upgrade has invalid costs.");
		return false;
	}
	FLoadout Next = EquippedMap;
	Next.Remove(Slot);
	if (!CanInstall(*NextItem, Slot, Calculate(Next), OutReason))
	{
		return false;
	}
	Next.Add(Slot, NextItem->ItemId);
	FLoadout NextMods = ModificationsMap;
	TArray<FChange> Changes;
	for (const FAshfallCountEntry& X : Current->UpgradeIngredients)
	{
		Changes.Add(FChange(X.Id.IsEmpty() ? NAME_None : FName(*X.Id), -X.Count));
	}
	const int32 SocketCount = ModificationSockets(Slot).Num();
	for (int32 Index = 0; Index < SocketCount; ++Index)
	{
		const FString Key = ModificationKey(Slot, Index);
		if (const FName* Module = NextMods.Find(Key))
		{
			if (!AcceptsModification(NextItem->ItemId, Slot, Index, *Module))
			{
				Changes.Add(FChange(*Module, 1));
				NextMods.Remove(Key);
			}
		}
	}
	return Commit(Next, Changes, -Current->UpgradeCredits, OutReason, &NextMods);
}

bool FAshfallCharacterModel::Commit(const FLoadout& Next, const TArray<FChange>& Changes, int32 CreditDelta, FString& OutReason, const FLoadout* NextModsIn,
	const TMap<FString, EAshfallCraftQuality>* NextQualityIn)
{
	const FLoadout NextMods = NextModsIn ? *NextModsIn : ModificationsMap;
	TMap<FString, EAshfallCraftQuality> NextQuality;
	for (const TPair<FString, EAshfallCraftQuality>& Entry : NextQualityIn ? *NextQualityIn : EquippedQualityMap)
	{
		if (Next.Contains(Entry.Key))
		{
			NextQuality.Add(Entry.Key, Entry.Value);
		}
	}
	PendingQuality = &NextQuality;
	const FStats Values = Calculate(Next, true, &NextMods);
	PendingQuality = nullptr;
	if (!CanStore(Changes, Values, Next, OutReason, &NextMods))
	{
		return false;
	}
	PendingValues = &Values;
	PendingEquipment = &Next;
	PendingModifications = &NextMods;
	const bool bApplied = Pack->TryApply(Changes, CreditDelta, OutReason);
	PendingValues = nullptr;
	PendingEquipment = nullptr;
	PendingModifications = nullptr;
	if (!bApplied)
	{
		return false;
	}
	EquippedMap = Next;
	ModificationsMap = NextMods;
	EquippedQualityMap = NextQuality;
	Calculated = Values;
	Changed.Broadcast();
	return true;
}

TArray<TPair<FName, int32>> FAshfallCharacterModel::LoseEquipment(TFunction<bool(const FString&, FName)> Keep, TFunction<bool(const FString&, FName)> KeepModule)
{
	TArray<TPair<FName, int32>> Lost;
	FLoadout Next = EquippedMap;
	FLoadout NextMods = ModificationsMap;
	for (const TPair<FString, FName>& Entry : Sorted(EquippedMap))
	{
		const bool bKept = IsCoreSlot(Entry.Key) || (Keep && Keep(Entry.Key, Entry.Value));
		// implants keep their modules; upgrades fitted to kept issue kit are lost with the rest
		if (bKept && StartsWithOrdinal(Entry.Key, TEXT("implant")))
		{
			continue;
		}
		if (!bKept)
		{
			Next.Remove(Entry.Key);
			Lost.Add(TPair<FName, int32>(Entry.Value, 1));
		}
		const FString Prefix = Entry.Key + TEXT(":");
		for (const TPair<FString, FName>& Mod : ModificationsMap)
		{
			if (!StartsWithOrdinal(Mod.Key, Prefix))
			{
				continue;
			}
			if (bKept && KeepModule && KeepModule(Entry.Key, Mod.Value))
			{
				continue;
			}
			NextMods.Remove(Mod.Key);
			Lost.Add(TPair<FName, int32>(Mod.Value, 1));
		}
	}
	if (Lost.Num() == 0)
	{
		return Lost;
	}
	const FStats Values = Calculate(Next, true, &NextMods);
	EquippedMap = Next;
	ModificationsMap = NextMods;
	Calculated = Values;
	Changed.Broadcast();
	return Lost;
}

bool FAshfallCharacterModel::IsEquipped(FName ItemId) const
{
	if (ItemId.IsNone())
	{
		return false;
	}
	for (const TPair<FString, FName>& Entry : EquippedMap)
	{
		if (Entry.Value == ItemId)
		{
			return true;
		}
	}
	return false;
}

// ------------------------------------------------------------------ capacity

bool FAshfallCharacterModel::CanApplyInventory(const TArray<FChange>& Changes, FString& OutReason) const
{
	return CanStore(Changes, Calculated, EquippedMap, OutReason);
}

FString FAshfallCharacterModel::CapacityFailure(const TMap<FName, int32>& FuturePack) const
{
	double Weight = 0.0;
	int32 Slots = 0;
	for (const TPair<FName, int32>& Entry : FuturePack)
	{
		Weight += double(ItemWeight(Entry.Key)) * Entry.Value;
		if (Entry.Value > 0)
		{
			++Slots;
		}
	}
	return CapacityReason(Weight, Slots, PendingValues ? *PendingValues : Calculated, PendingEquipment ? *PendingEquipment : EquippedMap,
		PendingModifications ? *PendingModifications : ModificationsMap);
}

FString FAshfallCharacterModel::CapacityReason(double PackWeightValue, int32 PackSlots, const FStats& Values, const FLoadout& Loadout, const FLoadout& Installed) const
{
	double EquippedWeight = 0.0;
	for (const TPair<FString, FName>& Entry : Loadout)
	{
		EquippedWeight += double(ItemWeight(Entry.Value));
	}
	double OldEquippedWeight = 0.0;
	for (const TPair<FString, FName>& Entry : EquippedMap)
	{
		OldEquippedWeight += double(ItemWeight(Entry.Value));
	}
	const double CurrentPack = PackWeight();
	const double OldStorage = FMath::Max(0.0, CurrentPack - StorageCapacity());
	const double OldAttachmentWeight = AttachmentWeight() + ModificationWeight(ModificationsMap);
	const double OldCarry = FMath::Max(0.0, CurrentPack + OldEquippedWeight + OldAttachmentWeight - CarryCapacity());
	const FAshfallCharacterStatBreakdown* Storage = Values.Find(TEXT("storageCapacity"));
	const FAshfallCharacterStatBreakdown* Carry = Values.Find(TEXT("carryCapacity"));
	const double StorageLimit = Storage ? double(Storage->FinalValue) : TNumericLimits<double>::Max();
	const double CarryLimit = Carry ? double(Carry->FinalValue) : TNumericLimits<double>::Max();
	if (FMath::Max(0, PackSlots - SlotCapacity(Values)) > FMath::Max(0, PackSlotsUsed() - PackSlotCapacity()))
	{
		return TEXT("Not enough pack slot capacity.");
	}
	if (FMath::Max(0.0, PackWeightValue - StorageLimit) > OldStorage + .001)
	{
		return TEXT("Not enough storage capacity.");
	}
	if (FMath::Max(0.0, PackWeightValue + EquippedWeight + double(FMath::Max(0.f, AttachmentWeight() + PendingAttachmentDelta)) + double(ModificationWeight(Installed)) - CarryLimit)
		> OldCarry + .001)
	{
		return TEXT("Not enough carrying capacity.");
	}
	return FString();
}

bool FAshfallCharacterModel::CanStore(const TArray<FChange>& Changes, const FStats& Values, const FLoadout& Loadout, FString& OutReason, const FLoadout* Installed) const
{
	TMap<FName, int64> Future;
	for (const FChange& Entry : Pack->Carried())
	{
		Future.Add(Entry.Key, Entry.Value);
	}
	for (const FChange& Change : Changes)
	{
		if (!Change.Key.IsNone())
		{
			Future.FindOrAdd(Change.Key) += Change.Value;
		}
	}
	double Weight = 0.0;
	int32 Slots = 0;
	for (const TPair<FName, int64>& Entry : Future)
	{
		Weight += double(ItemWeight(Entry.Key)) * double(Entry.Value);
		if (Entry.Value > 0)
		{
			++Slots;
		}
	}
	const FString Failure = CapacityReason(Weight, Slots, Values, Loadout, Installed ? *Installed : ModificationsMap);
	OutReason = Failure.IsEmpty() ? FString(TEXT("ok")) : Failure;
	return Failure.IsEmpty();
}

// ------------------------------------------------------------------ progression

const FAshfallCharacterSkill* FAshfallCharacterModel::FindSkill(const FString& Id) const
{
	return Data().Skills.FindByPredicate([&Id](const FAshfallCharacterSkill& S) { return Same(S.Id, Id); });
}

bool FAshfallCharacterModel::TryRaiseAttribute(const FString& Id, FString& OutReason)
{
	const FAshfallCharacterAttribute* A = Data().Attributes.FindByPredicate([&Id](const FAshfallCharacterAttribute& X) { return Same(X.Id, Id); });
	if (!A || A->Cost < 1 || BaseAttribute(Id) >= A->Maximum)
	{
		OutReason = TEXT("This attribute cannot be increased.");
		return false;
	}
	if (AttributePointsValue < A->Cost)
	{
		OutReason = TEXT("Not enough attribute points.");
		return false;
	}
	AttributePointsValue -= A->Cost;
	AttributesMap.FindOrAdd(Id)++;
	Recalculate();
	OutReason = TEXT("ok");
	return true;
}

int32 FAshfallCharacterModel::SkillTrainingCap(const FString& Id) const
{
	const FAshfallCharacterSkill* S = FindSkill(Id);
	if (!S)
	{
		return 0;
	}
	if (Data().SkillCapPerAttribute <= 0.f || S->Dependencies.Num() == 0)
	{
		return S->Maximum;
	}
	float InitialWeighted = 0.f, CurrentWeighted = 0.f;
	bool bHasAttrDep = false;
	for (const FAshfallCharacterDependency& Dep : S->Dependencies)
	{
		if (Dep.Factor <= 0.f)
		{
			continue;
		}
		const FAshfallCharacterAttribute* Attr = Data().Attributes.FindByPredicate([&Dep](const FAshfallCharacterAttribute& A) { return Same(A.Id, Dep.Stat); });
		if (!Attr)
		{
			continue;
		}
		InitialWeighted += Attr->Initial * Dep.Factor;
		CurrentWeighted += BaseAttribute(Attr->Id) * Dep.Factor;
		bHasAttrDep = true;
	}
	if (!bHasAttrDep)
	{
		return S->Maximum;
	}
	const float Growth = FMath::Max(0.f, CurrentWeighted - InitialWeighted);
	const int32 BaseCap = FMath::Max(S->Initial, FMath::Max(0, Data().InitialSkillCap));
	const int32 Cap = BaseCap + FMath::FloorToInt(Growth * Data().SkillCapPerAttribute + 1e-4f);
	return FMath::Min(S->Maximum, Cap);
}

bool FAshfallCharacterModel::IsSkillCappedByAttributes(const FString& Id) const
{
	const FAshfallCharacterSkill* S = FindSkill(Id);
	if (!S)
	{
		return false;
	}
	const int32 Cap = SkillTrainingCap(Id);
	return TrainedSkill(Id) >= Cap && Cap < S->Maximum;
}

FString FAshfallCharacterModel::SkillCapReason(const FString& Id) const
{
	const FAshfallCharacterSkill* S = FindSkill(Id);
	if (!S)
	{
		return TEXT("This skill cannot be trained further.");
	}
	const int32 Cap = SkillTrainingCap(Id);
	TArray<FString> Labels;
	for (const FAshfallCharacterDependency& D : S->Dependencies)
	{
		if (D.Factor > 0.f)
		{
			const FString Label = Data().Label(D.Stat);
			if (!Contains(Labels, Label))
			{
				Labels.Add(Label);
			}
		}
	}
	FString Attrs;
	if (Labels.Num() == 0)
	{
		Attrs = TEXT("primary attributes");
	}
	else if (Labels.Num() == 1)
	{
		Attrs = Labels[0];
	}
	else
	{
		const FString Last = Labels.Pop();
		Attrs = FString::Join(Labels, TEXT(", ")) + TEXT(" or ") + Last;
	}
	return FString::Printf(TEXT("Base attributes too low (cap +%d). Upgrade %s to train %s further."), Cap, *Attrs, *S->Label);
}

bool FAshfallCharacterModel::TryRaiseSkill(const FString& Id, FString& OutReason)
{
	const FAshfallCharacterSkill* S = FindSkill(Id);
	if (!S || S->Cost < 1 || S->TrainingStep < 1 || TrainedSkill(Id) >= S->Maximum)
	{
		OutReason = TEXT("This skill cannot be trained further.");
		return false;
	}
	const int32 Cap = SkillTrainingCap(Id);
	if (TrainedSkill(Id) >= Cap)
	{
		OutReason = SkillCapReason(Id);
		return false;
	}
	if (SkillPointsValue < S->Cost)
	{
		OutReason = TEXT("Not enough skill points.");
		return false;
	}
	SkillPointsValue -= S->Cost;
	int32& Value = SkillsMap.FindOrAdd(Id);
	Value = int32(FMath::Min(int64(Cap), int64(Value) + S->TrainingStep));
	if (Value >= S->Maximum)
	{
		UseProgressMap.Remove(Id);
	}
	Recalculate();
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCharacterModel::GrantSkillUse(const FString& Id, float Amount, int32& OutWhole)
{
	OutWhole = 0;
	const FAshfallCharacterSkill* S = FindSkill(Id);
	if (!S || !(Amount > 0.f) || FMath::IsNaN(Amount) || !FMath::IsFinite(Amount))
	{
		return false;
	}
	const int32 Current = TrainedSkill(Id);
	if (Current >= S->Maximum)
	{
		UseProgressMap.Remove(Id);
		return true;
	}
	const int32 Cap = SkillTrainingCap(Id);
	if (Current >= Cap)
	{
		return true;
	}
	const double Clamped = FMath::Min(double(Amount), double(Cap - Current));
	const int32* Have = UseProgressMap.Find(Id);
	int64 Milli = int64(Have ? *Have : 0) + int64(FMath::RoundHalfToEven(Clamped * 1000.0));
	OutWhole = int32(FMath::Min(int64(Cap - Current), Milli / 1000));
	Milli -= OutWhole * 1000LL;
	const int32 NextSkill = Current + OutWhole;
	if (NextSkill >= S->Maximum)
	{
		UseProgressMap.Remove(Id);
	}
	else
	{
		UseProgressMap.Add(Id, int32(FMath::Min<int64>(999, FMath::Max<int64>(0, Milli))));
	}
	if (OutWhole > 0)
	{
		SkillsMap.Add(Id, NextSkill);
		Recalculate();
	}
	else
	{
		Changed.Broadcast();
	}
	return true;
}

float FAshfallCharacterModel::SkillUseProgress(const FString& Id) const
{
	const int32* Value = UseProgressMap.Find(Id);
	return Value ? *Value / 1000.f : 0.f;
}

bool FAshfallCharacterModel::GrantExperience(int32 Amount, FString& OutReason)
{
	if (Amount < 0 || Data().ExperiencePerLevel < 1)
	{
		OutReason = TEXT("Invalid experience award.");
		return false;
	}
	const int64 Total = int64(ExperienceValue) + Amount;
	const int64 Levels = Total / Data().ExperiencePerLevel;
	const int64 A = int64(AttributePointsValue) + Levels * FMath::Max(0, Data().AttributePointsPerLevel);
	const int64 S = int64(SkillPointsValue) + Levels * FMath::Max(0, Data().SkillPointsPerLevel);
	if (int64(LevelValue) + Levels > MAX_int32 || A > MAX_int32 || S > MAX_int32)
	{
		OutReason = TEXT("Progression limit reached.");
		return false;
	}
	ExperienceValue = int32(Total % Data().ExperiencePerLevel);
	LevelValue += int32(Levels);
	AttributePointsValue = int32(A);
	SkillPointsValue = int32(S);
	Recalculate();
	OutReason = TEXT("ok");
	return true;
}

void FAshfallCharacterModel::SetEffects(const FString& Source, const TArray<FAshfallCharacterModifier>* Modifiers)
{
	// C# throws for a missing source id; a C++ caller gets a check instead.
	check(!Source.IsEmpty());
	if (!Modifiers)
	{
		Effects.Remove(Source);
	}
	else
	{
		Effects.Add(Source, *Modifiers);
	}
	Recalculate();
}

void FAshfallCharacterModel::Recalculate()
{
	Calculated = Calculate(EquippedMap);
	Changed.Broadcast();
}

FAshfallCharacterModel::FStats FAshfallCharacterModel::Calculate(const FLoadout& Loadout, bool bIncludeEquipment, const FLoadout* Installed) const
{
	TArray<FAshfallCharacterModifier> Mods;
	for (const TPair<FString, TArray<FAshfallCharacterModifier>>& Entry : Sorted(Effects))
	{
		Mods.Append(Entry.Value);
	}
	if (bIncludeEquipment)
	{
		const FStats Independent = Calculate(FLoadout(), false);
		for (const FAshfallCharacterSlot& Core : Data().Slots)
		{
			if (!Core.CoreEquipment.IsNone() && Loadout.Contains(Core.Id))
			{
				Mods.Append(Core.CoreModifiers);
			}
		}
		const FLoadout& Fitted = Installed ? *Installed : ModificationsMap;
		const TMap<FString, EAshfallCraftQuality>& Qualities = PendingQuality ? *PendingQuality : EquippedQualityMap;
		TArray<const FAshfallCharacterEquipment*> Active;
		FString Ignored;
		for (const TPair<FString, FName>& EquippedItem : Sorted(Loadout))
		{
			const FAshfallCharacterEquipment* Item = Equipment(EquippedItem.Value);
			if (!Item || !MeetsIn(Item->OperatingRequirements, Independent, Ignored))
			{
				continue;
			}
			Active.Add(Item);
			const EAshfallCraftQuality* Made = Qualities.Find(EquippedItem.Key);
			const EAshfallCraftQuality Q = Made ? *Made : EAshfallCraftQuality::Standard;
			const float Scale = 1.f + Data().ArmourQualityStep * (int32(Q) - int32(EAshfallCraftQuality::Standard));
			for (const FAshfallCharacterModifier& M : Item->Modifiers)
			{
				if (Same(M.Stat, TEXT("armour")) && Q != EAshfallCraftQuality::Standard)
				{
					Mods.Add({ M.Stat, M.Flat * Scale, M.Percent });
				}
				else
				{
					Mods.Add(M);
				}
			}
			const TArray<FAshfallCharacterModificationSocket> ItemSockets = Sockets(Item->ItemId, EquippedItem.Key);
			for (int32 Index = 0; Index < ItemSockets.Num(); ++Index)
			{
				const FName* ModuleId = Fitted.Find(ModificationKey(EquippedItem.Key, Index));
				if (ModuleId && AcceptsModification(Item->ItemId, EquippedItem.Key, Index, *ModuleId))
				{
					const FAshfallCharacterModification* Module = Modification(*ModuleId);
					if (MeetsIn(Module->OperatingRequirements, Independent, Ignored))
					{
						Mods.Append(Module->Modifiers);
					}
				}
			}
		}
		FStats EffectiveAttributes;
		for (const FAshfallCharacterAttribute& A : Data().Attributes)
		{
			if (!A.Id.IsEmpty())
			{
				AddStat(EffectiveAttributes, Mods, A.Id, float(A.Initial), float(BaseAttribute(A.Id) - A.Initial), nullptr, 0.f, 100000.f);
			}
		}
		for (const FAshfallCharacterEquipment* Item : Active)
		{
			const FAshfallCharacterStatBreakdown* Str = EffectiveAttributes.Find(TEXT("strength"));
			const FAshfallCharacterStatBreakdown* End = EffectiveAttributes.Find(TEXT("endurance"));
			if ((Str && Str->FinalValue < Item->ComfortableStrength) || (End && End->FinalValue < Item->ComfortableEndurance))
			{
				Mods.Add({ TEXT("movementSpeed"), 0.f, -FMath::Clamp(Item->MovementPenalty, 0.f, 1.f) });
				Mods.Add({ TEXT("stamina"), 0.f, -FMath::Clamp(Item->StaminaPenalty, 0.f, 1.f) });
			}
		}
	}
	FStats Result;
	for (const FAshfallCharacterAttribute& A : Data().Attributes)
	{
		if (!A.Id.IsEmpty())
		{
			AddStat(Result, Mods, A.Id, float(A.Initial), float(BaseAttribute(A.Id) - A.Initial), nullptr, 0.f, 100000.f);
		}
	}
	for (const FAshfallCharacterSkill& S : Data().Skills)
	{
		if (!S.Id.IsEmpty())
		{
			AddStat(Result, Mods, S.Id, float(S.Initial), float(TrainedSkill(S.Id) - S.Initial), &S.Dependencies, 0.f, 100000.f);
		}
	}
	for (const FAshfallCharacterDerivedStat& D : Data().DerivedStats)
	{
		if (!D.Id.IsEmpty())
		{
			AddStat(Result, Mods, D.Id, D.Initial, D.PerLevel * (LevelValue - 1), &D.Dependencies, D.Minimum, D.Maximum);
		}
	}
	return Result;
}

// ------------------------------------------------------------------ save

FAshfallCharacterState FAshfallCharacterModel::Capture() const
{
	FAshfallCharacterState S;
	S.Level = LevelValue;
	S.Experience = ExperienceValue;
	S.AttributePoints = AttributePointsValue;
	S.SkillPoints = SkillPointsValue;
	for (const TPair<FString, int32>& Entry : Sorted(AttributesMap))
	{
		S.Attributes.Add({ Entry.Key, Entry.Value });
	}
	for (const TPair<FString, int32>& Entry : Sorted(SkillsMap))
	{
		S.Skills.Add({ Entry.Key, Entry.Value });
	}
	for (const TPair<FString, int32>& Entry : Sorted(UseProgressMap))
	{
		if (Entry.Value > 0)
		{
			S.UseProgress.Add({ Entry.Key, Entry.Value });
		}
	}
	for (const TPair<FString, FName>& Entry : Sorted(EquippedMap))
	{
		const EAshfallCraftQuality Q = EquippedQuality(Entry.Key);
		S.Equipped.Add({ Entry.Key, Entry.Value, Q == EAshfallCraftQuality::Standard ? FString() : AshfallCraftQuality::ToString(Q) });
	}
	for (const TPair<FString, FName>& Entry : Sorted(ModificationsMap))
	{
		FAshfallCharacterModificationEntry Row;
		if (SplitKey(Entry.Key, Row.Slot, Row.SocketIndex))
		{
			Row.ItemId = Entry.Value;
			S.Modifications.Add(Row);
		}
	}
	return S;
}

TArray<FString> FAshfallCharacterModel::Restore(const FAshfallCharacterState* State)
{
	Reset();
	TArray<FString> Skipped;
	if (State)
	{
		LevelValue = FMath::Max(1, State->Level);
		ExperienceValue = FMath::Clamp(State->Experience, 0, FMath::Max(0, Data().ExperiencePerLevel - 1));
		AttributePointsValue = FMath::Max(0, State->AttributePoints);
		SkillPointsValue = FMath::Max(0, State->SkillPoints);
		for (const FAshfallCountEntry& A : State->Attributes)
		{
			const FAshfallCharacterAttribute* Spec = Data().Attributes.FindByPredicate([&A](const FAshfallCharacterAttribute& X) { return Same(X.Id, A.Id); });
			if (Spec)
			{
				AttributesMap.Add(A.Id, FMath::Clamp(A.Count, 0, Spec->Maximum));
			}
			else if (!A.Id.IsEmpty())
			{
				Skipped.Add(A.Id);
			}
		}
		for (const FAshfallCountEntry& S : State->Skills)
		{
			const FAshfallCharacterSkill* Spec = FindSkill(S.Id);
			if (Spec)
			{
				SkillsMap.Add(S.Id, FMath::Clamp(S.Count, 0, Spec->Maximum));
			}
			else if (!S.Id.IsEmpty())
			{
				Skipped.Add(S.Id);
			}
		}
		for (const FAshfallCountEntry& U : State->UseProgress)
		{
			const FAshfallCharacterSkill* Spec = FindSkill(U.Id);
			if (Spec && TrainedSkill(U.Id) < Spec->Maximum)
			{
				UseProgressMap.Add(U.Id, FMath::Clamp(U.Count, 0, 999));
			}
		}
		EquippedMap.Reset();
		ModificationsMap.Reset();
		for (const FAshfallSlotEntry& E : State->Equipped)
		{
			if (Accepts(E.ItemId, E.Slot) && Pack->Spec(E.ItemId) != nullptr && !EquippedMap.Contains(E.Slot))
			{
				EquippedMap.Add(E.Slot, E.ItemId);
				if (Same(E.Quality, TEXT("Rough")))
				{
					EquippedQualityMap.Add(E.Slot, EAshfallCraftQuality::Rough);
				}
				else if (Same(E.Quality, TEXT("Fine")))
				{
					EquippedQualityMap.Add(E.Slot, EAshfallCraftQuality::Fine);
				}
			}
			else if (!E.ItemId.IsNone())
			{
				Skipped.Add(E.ItemId.ToString());
			}
		}
		FillMissingCoreSlots();
		for (const FAshfallCharacterModificationEntry& Entry : State->Modifications)
		{
			const FString Key = ModificationKey(Entry.Slot, Entry.SocketIndex);
			if (AcceptsModification(Equipped(Entry.Slot), Entry.Slot, Entry.SocketIndex, Entry.ItemId) && !ModificationsMap.Contains(Key))
			{
				ModificationsMap.Add(Key, Entry.ItemId);
			}
			else if (!Entry.ItemId.IsNone())
			{
				Skipped.Add(Entry.ItemId.ToString());
			}
		}
	}
	Recalculate();
	return Skipped;
}
