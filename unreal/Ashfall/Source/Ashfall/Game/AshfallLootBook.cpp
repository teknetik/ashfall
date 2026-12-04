#include "Game/AshfallLootBook.h"

#include "Game/AshfallJson.h"
#include "Game/AshfallShopModel.h"

FString FAshfallItemStack::ToString() const
{
	return FString::Printf(TEXT("%s ×%d"), *ItemId.ToString(), Quantity);
}

// ---- SplitMix64 ----------------------------------------------------------------------------------------------------

uint64 FAshfallLootRng::NextULong()
{
	State += 0x9E3779B97F4A7C15ULL;
	uint64 Z = State;
	Z = (Z ^ (Z >> 30)) * 0xBF58476D1CE4E5B9ULL;
	Z = (Z ^ (Z >> 27)) * 0x94D049BB133111EBULL;
	return Z ^ (Z >> 31);
}

double FAshfallLootRng::NextDouble()
{
	return double(NextULong() >> 11) * (1.0 / double(1ULL << 53));
}

int32 FAshfallLootRng::NextInt(int32 Count)
{
	return Count <= 1 ? 0 : int32(NextULong() % uint64(Count));
}

FString FAshfallLootRng::Save() const
{
	return FString::Printf(TEXT("%016llx"), (unsigned long long)State);
}

bool FAshfallLootRng::TryParse(const FString& Text, uint64& OutState)
{
	const FString Trimmed = Text.TrimStartAndEnd();
	if (Trimmed.IsEmpty())
	{
		return false;
	}
	// Leading zeros are allowed beyond 16 digits; the value must fit in 64 bits.
	uint64 Value = 0;
	int32 Significant = 0;
	for (const TCHAR Char : Trimmed)
	{
		int32 Digit;
		if (Char >= '0' && Char <= '9') Digit = Char - '0';
		else if (Char >= 'a' && Char <= 'f') Digit = Char - 'a' + 10;
		else if (Char >= 'A' && Char <= 'F') Digit = Char - 'A' + 10;
		else return false;
		if (Significant > 0 || Digit != 0)
		{
			if (++Significant > 16)
			{
				return false;
			}
		}
		Value = (Value << 4) | uint64(Digit);
	}
	OutState = Value;
	return true;
}

// ---- LootBook ------------------------------------------------------------------------------------------------------

FString FAshfallLootBook::Key(const FString& TableId, FName ItemId)
{
	return TableId + TEXT("/") + ItemId.ToString();
}

int32 FAshfallLootBook::Misses(const FString& TableId, FName ItemId) const
{
	const int32* Found = MissMap.Find(Key(TableId, ItemId));
	return Found ? *Found : 0;
}

bool FAshfallLootBook::HasCollected(FName ItemId) const
{
	return !ItemId.IsNone() && CollectedSet.Contains(ItemId);
}

void FAshfallLootBook::Forget(FName ItemId)
{
	if (!ItemId.IsNone())
	{
		CollectedSet.Remove(ItemId);
	}
}

void FAshfallLootBook::MarkCollected(FName ItemId)
{
	if (!ItemId.IsNone())
	{
		CollectedSet.Add(ItemId);
	}
}

TArray<FAshfallItemStack> FAshfallLootBook::Roll(const FAshfallLootTable* Table)
{
	TArray<FAshfallItemStack> Result;
	if (!Table)
	{
		return Result;
	}
	RollCount++;
	for (const FAshfallLootEntry& Entry : Table->Entries)
	{
		if (Entry.ItemId.IsNone())
		{
			continue;
		}
		bool bHit;
		if (Entry.bGuaranteeUntilCollected && !CollectedSet.Contains(Entry.ItemId))
		{
			bHit = true;
		}
		else if (Entry.Chance >= 1)
		{
			bHit = true;
		}
		else if (Entry.Chance <= 0)
		{
			continue;
		}
		else
		{
			const FString K = Key(Table->Id, Entry.ItemId);
			const int32 Missed = MissMap.FindRef(K);
			const double RollValue = Rng.NextDouble();
			bHit = RollValue < double(Entry.Chance) || (Entry.PityAfter > 0 && Missed >= Entry.PityAfter);
			if (bHit)
			{
				MissMap.Remove(K);
			}
			else
			{
				MissMap.Add(K, Missed + 1);
			}
		}
		if (!bHit)
		{
			continue;
		}
		const int32 Min = FMath::Max(1, Entry.MinQuantity);
		const int32 Max = FMath::Max(Min, Entry.MaxQuantity);
		const int32 Quantity = Min + (Max > Min ? Rng.NextInt(Max - Min + 1) : 0);
		if (FAshfallItemStack* Existing = Result.FindByPredicate([&Entry](const FAshfallItemStack& S) { return S.ItemId == Entry.ItemId; }))
		{
			Existing->Quantity += Quantity;
		}
		else
		{
			Result.Emplace(Entry.ItemId, Quantity);
		}
	}
	return Result;
}

FAshfallLootState FAshfallLootBook::Capture() const
{
	FAshfallLootState State;
	State.Rng = Rng.Save();
	State.Rolls = RollCount;
	TArray<FString> Keys;
	MissMap.GetKeys(Keys);
	Keys.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	for (const FString& K : Keys)
	{
		State.Misses.Add({ K, MissMap[K] });
	}
	for (const FName& Id : CollectedSet)
	{
		State.Collected.Add(Id.ToString());
	}
	State.Collected.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	return State;
}

bool FAshfallLootBook::Restore(const FAshfallLootState* State)
{
	uint64 Value = 0;
	if (!State || !FAshfallLootRng::TryParse(State->Rng, Value))
	{
		return false;
	}
	Rng = FAshfallLootRng(Value);
	RollCount = FMath::Max(0, State->Rolls);
	MissMap.Reset();
	CollectedSet.Reset();
	for (const FAshfallCountEntry& Miss : State->Misses)
	{
		if (!Miss.Id.IsEmpty() && Miss.Count > 0)
		{
			MissMap.Add(Miss.Id, Miss.Count);
		}
	}
	for (const FString& Id : State->Collected)
	{
		if (!Id.IsEmpty())
		{
			CollectedSet.Add(FName(*Id));
		}
	}
	return true;
}

// ---- SalvageContents -----------------------------------------------------------------------------------------------

FAshfallSalvageContents::FAshfallSalvageContents(const TArray<FAshfallItemStack>& Items)
{
	for (const FAshfallItemStack& S : Items)
	{
		if (S.ItemId.IsNone() || S.Quantity <= 0)
		{
			continue;
		}
		if (FAshfallItemStack* Existing = StackList.FindByPredicate([&S](const FAshfallItemStack& X) { return X.ItemId == S.ItemId; }))
		{
			Existing->Quantity += S.Quantity;
		}
		else
		{
			StackList.Add(S);
		}
	}
}

EAshfallItemRarity FAshfallSalvageContents::BestRarity(const FAshfallShopModel& Pack) const
{
	EAshfallItemRarity Best = EAshfallItemRarity::Common;
	for (const FAshfallItemStack& S : StackList)
	{
		const FAshfallItemSpec* Spec = Pack.Spec(S.ItemId);
		if (Spec && Spec->Rarity > Best)
		{
			Best = Spec->Rarity;
		}
	}
	return Best;
}

int32 FAshfallSalvageContents::Quantity(FName Id) const
{
	const FAshfallItemStack* S = StackList.FindByPredicate([Id](const FAshfallItemStack& X) { return X.ItemId == Id; });
	return S ? S->Quantity : 0;
}

int32 FAshfallSalvageContents::Take(FAshfallShopModel& Pack, FName Id, int32 Count, FString& OutReason)
{
	const int32 Index = StackList.IndexOfByPredicate([Id](const FAshfallItemStack& X) { return X.ItemId == Id; });
	if (Index == INDEX_NONE || Count < 1)
	{
		OutReason = TEXT("not_here");
		return 0;
	}
	if (!Pack.Spec(Id))
	{
		OutReason = TEXT("unknown");
		return 0;
	}
	int32 High = FMath::Min(FMath::Min(Count, StackList[Index].Quantity), Pack.Room(Id));
	int32 Low = 0;
	FString Refusal = High < 1 ? TEXT("stack_full") : FString();
	while (Low < High)
	{
		const int32 Middle = Low + (High - Low + 1) / 2;
		FString Why;
		if (Pack.CanApply({ { Id, Middle } }, 0, Why))
		{
			Low = Middle;
		}
		else
		{
			High = Middle - 1;
			Refusal = Why;
		}
	}
	if (Low < 1)
	{
		OutReason = Refusal.IsEmpty() ? TEXT("capacity") : Refusal;
		return 0;
	}
	if (!Pack.TryApply({ { Id, Low } }, 0, OutReason))
	{
		return 0;
	}
	StackList[Index].Quantity -= Low;
	if (StackList[Index].Quantity <= 0)
	{
		StackList.RemoveAt(Index);
	}
	OutReason = TEXT("ok");
	return Low;
}

bool FAshfallSalvageContents::Collect(FAshfallShopModel& Pack, TArray<FAshfallItemStack>& OutTaken, TArray<FAshfallItemStack>& OutLeft)
{
	OutTaken.Reset();
	OutLeft.Reset();
	for (const FAshfallItemStack& S : StackList)
	{
		const int32 Room = Pack.Spec(S.ItemId) ? Pack.Room(S.ItemId) : 0;
		int32 High = FMath::Min(Room, S.Quantity);
		int32 Low = 0;
		while (Low < High)
		{
			const int32 Middle = Low + (High - Low + 1) / 2;
			TArray<FAshfallShopModel::FChange> Proposal;
			for (const FAshfallItemStack& T : OutTaken)
			{
				Proposal.Emplace(T.ItemId, T.Quantity);
			}
			Proposal.Emplace(S.ItemId, Middle);
			FString Why;
			if (Pack.CanApply(Proposal, 0, Why))
			{
				Low = Middle;
			}
			else
			{
				High = Middle - 1;
			}
		}
		if (Low > 0)
		{
			OutTaken.Emplace(S.ItemId, Low);
		}
		if (Low < S.Quantity)
		{
			OutLeft.Emplace(S.ItemId, S.Quantity - Low);
		}
	}
	if (OutTaken.Num() > 0)
	{
		TArray<FAshfallShopModel::FChange> Changes;
		for (const FAshfallItemStack& T : OutTaken)
		{
			Changes.Emplace(T.ItemId, T.Quantity);
		}
		FString Why;
		if (!Pack.TryApply(Changes, 0, Why))
		{
			OutLeft = StackList;
			OutTaken.Reset();
			return false;
		}
	}
	StackList = OutLeft;
	return OutTaken.Num() > 0;
}

// ---- LootState JSON ------------------------------------------------------------------------------------------------

TSharedRef<FJsonObject> FAshfallLootState::ToJson() const
{
	const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetStringField(TEXT("rng"), Rng);
	O->SetNumberField(TEXT("rolls"), Rolls);
	TArray<TSharedPtr<FJsonValue>> Rows;
	for (const FAshfallCountEntry& M : Misses)
	{
		const TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("id"), M.Id);
		Row->SetNumberField(TEXT("count"), M.Count);
		Rows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("misses"), Rows);
	TArray<TSharedPtr<FJsonValue>> Ids;
	for (const FString& Id : Collected)
	{
		Ids.Add(MakeShared<FJsonValueString>(Id));
	}
	O->SetArrayField(TEXT("collected"), Ids);
	return O;
}

FAshfallLootState FAshfallLootState::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	FAshfallLootState S;
	S.Rng = AshfallJson::GetString(Object, TEXT("rng"));
	S.Rolls = AshfallJson::GetInt(Object, TEXT("rolls"));
	for (const TSharedPtr<FJsonObject>& Row : AshfallJson::GetObjectArray(Object, TEXT("misses")))
	{
		S.Misses.Add({ AshfallJson::GetString(Row, TEXT("id")), AshfallJson::GetInt(Row, TEXT("count")) });
	}
	S.Collected = AshfallJson::GetStringArray(Object, TEXT("collected"));
	return S;
}

// ---- SalvageSearch -------------------------------------------------------------------------------------------------

bool FAshfallSalvageSearch::Begin(float Now, const FVector& Player)
{
	if (StateValue != EAshfallSalvageNodeState::Ready)
	{
		return false;
	}
	StateValue = EAshfallSalvageNodeState::Searching;
	StartedAt = Now;
	Origin = Player;
	return true;
}

float FAshfallSalvageSearch::Progress(float Now) const
{
	if (StateValue == EAshfallSalvageNodeState::Searching)
	{
		return FMath::Clamp((Now - StartedAt) / FMath::Max(.01f, SearchSeconds), 0.f, 1.f);
	}
	return StateValue == EAshfallSalvageNodeState::Depleted ? 1.f : 0.f;
}

float FAshfallSalvageSearch::RespawnRemaining(float Now) const
{
	return StateValue == EAshfallSalvageNodeState::Depleted ? FMath::Max(0.f, RespawnSeconds - (Now - DepletedAt)) : 0.f;
}

EAshfallSalvageTick FAshfallSalvageSearch::Tick(float Now, const FVector& Player, bool bPlaying)
{
	switch (StateValue)
	{
	case EAshfallSalvageNodeState::Searching:
	{
		FVector Moved = Player - Origin;
		Moved.Y = 0; // Unity space: Y is up
		if (!bPlaying || float(Moved.Size()) > CancelDistance)
		{
			StateValue = EAshfallSalvageNodeState::Ready;
			return EAshfallSalvageTick::Cancelled;
		}
		if (Now - StartedAt >= SearchSeconds)
		{
			StateValue = EAshfallSalvageNodeState::Depleted;
			DepletedAt = Now;
			return EAshfallSalvageTick::Completed;
		}
		return EAshfallSalvageTick::None;
	}
	case EAshfallSalvageNodeState::Depleted:
		if (Now - DepletedAt >= RespawnSeconds)
		{
			StateValue = EAshfallSalvageNodeState::Ready;
			return EAshfallSalvageTick::Respawned;
		}
		return EAshfallSalvageTick::None;
	default:
		return EAshfallSalvageTick::None;
	}
}
