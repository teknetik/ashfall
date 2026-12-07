#include "Game/AshfallJobBoard.h"

#include "Dom/JsonValue.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallShopModel.h"

namespace AshfallJobBoardLocal
{
	EAshfallJobHardness ParseHardness(const FString& Raw)
	{
		if (Raw.Equals(TEXT("Hazardous"), ESearchCase::IgnoreCase)) return EAshfallJobHardness::Hazardous;
		if (Raw.Equals(TEXT("HighRisk"), ESearchCase::IgnoreCase)) return EAshfallJobHardness::HighRisk;
		if (Raw.Equals(TEXT("Extreme"), ESearchCase::IgnoreCase)) return EAshfallJobHardness::Extreme;
		return EAshfallJobHardness::Routine;
	}

	EAshfallJobKind ParseKind(const FString& Raw)
	{
		if (Raw.Equals(TEXT("HuntAndCollect"), ESearchCase::IgnoreCase)) return EAshfallJobKind::HuntAndCollect;
		if (Raw.Equals(TEXT("AreaRetrieve"), ESearchCase::IgnoreCase)) return EAshfallJobKind::AreaRetrieve;
		return EAshfallJobKind::CollectItem;
	}

	FString ItemDisplayName(const FAshfallShopModel& Shop, FName ItemId)
	{
		if (ItemId.IsNone()) return FString();
		const FAshfallItemSpec* Spec = Shop.Spec(ItemId);
		return Spec && !Spec->Name.IsEmpty() ? Spec->Name : ItemId.ToString();
	}

	void ParseCatalogObject(const TSharedPtr<FJsonObject>& Root, FAshfallJobBoardCatalog& OutCatalog)
	{
		OutCatalog = FAshfallJobBoardCatalog();
		OutCatalog.MaxActiveJobs = FMath::Max(1, AshfallJson::GetInt(Root, TEXT("maxActiveJobs"), 3));
		for (const TSharedPtr<FJsonObject>& O : AshfallJson::GetObjectArray(Root, TEXT("jobs")))
		{
			const FString Id = AshfallJson::GetString(O, TEXT("id"));
			if (Id.IsEmpty()) continue;
			FAshfallJobDefinition& D = OutCatalog.Jobs.AddDefaulted_GetRef();
			D.Id = Id;
			D.Title = AshfallJson::GetString(O, TEXT("title"), Id);
			D.Requester = AshfallJson::GetString(O, TEXT("requester"));
			D.Area = AshfallJson::GetString(O, TEXT("area"));
			D.Brief = AshfallJson::GetString(O, TEXT("brief"));
			D.Hardness = ParseHardness(AshfallJson::GetString(O, TEXT("hardness")));
			D.Kind = ParseKind(AshfallJson::GetString(O, TEXT("kind")));
			D.RequiredKillDroid = AshfallJson::GetString(O, TEXT("requiredKillDroid"));
			D.RequiredKillCount = FMath::Max(0, AshfallJson::GetInt(O, TEXT("requiredKillCount"), 0));
			const FString ReqItem = AshfallJson::GetString(O, TEXT("requiredItemId"));
			D.RequiredItemId = ReqItem.IsEmpty() ? NAME_None : FName(*ReqItem);
			D.RequiredItemCount = FMath::Max(0, AshfallJson::GetInt(O, TEXT("requiredItemCount"), 0));
			D.RewardCredits = FMath::Max(0, AshfallJson::GetInt(O, TEXT("rewardCredits"), 0));
			const FString RewItem = AshfallJson::GetString(O, TEXT("rewardItemId"));
			D.RewardItemId = RewItem.IsEmpty() ? NAME_None : FName(*RewItem);
			D.RewardQuantity = FMath::Max(0, AshfallJson::GetInt(O, TEXT("rewardQuantity"), 0));
			const FString RepItem = AshfallJson::GetString(O, TEXT("repeatRewardItemId"));
			D.RepeatRewardItemId = RepItem.IsEmpty() ? NAME_None : FName(*RepItem);
			D.RepeatRewardQuantity = FMath::Max(0, AshfallJson::GetInt(O, TEXT("repeatRewardQuantity"), 0));
			D.TargetKey = AshfallJson::GetString(O, TEXT("targetKey"));
			D.TargetLabel = AshfallJson::GetString(O, TEXT("targetLabel"));
			D.PickupUnityPos = AshfallJson::GetVector3(O, TEXT("pickupPosition"));
			D.EncounterHintFragment = AshfallJson::GetString(O, TEXT("encounterHint"));
		}
	}
}

const FAshfallJobDefinition* FAshfallJobBoardCatalog::FindJob(const FString& JobId) const
{
	if (JobId.IsEmpty()) return nullptr;
	return Jobs.FindByPredicate([&JobId](const FAshfallJobDefinition& D) { return D.Id.Equals(JobId, ESearchCase::CaseSensitive); });
}

bool FAshfallJobBoardCatalog::LoadFile(const FString& Path, FAshfallJobBoardCatalog& OutCatalog, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::LoadObjectFile(Path, Root, OutError)) return false;
	AshfallJobBoardLocal::ParseCatalogObject(Root, OutCatalog);
	OutError.Reset();
	return true;
}

bool FAshfallJobBoardCatalog::LoadJson(const FString& Json, FAshfallJobBoardCatalog& OutCatalog, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::ParseObject(Json, Root, OutError)) return false;
	AshfallJobBoardLocal::ParseCatalogObject(Root, OutCatalog);
	OutError.Reset();
	return true;
}

FAshfallJobBoardModel::FAshfallJobBoardModel(const FAshfallJobBoardCatalog& InCatalog)
	: CatalogData(InCatalog)
{
}

int32 FAshfallJobBoardModel::CompletedCount(const FString& JobId) const
{
	const int32* Found = CompletedCounts.Find(JobId);
	return Found ? *Found : 0;
}

bool FAshfallJobBoardModel::IsActive(const FString& JobId) const
{
	return FindActive(JobId) != nullptr;
}

const FAshfallActiveJobState* FAshfallJobBoardModel::FindActive(const FString& JobId) const
{
	return ActiveList.FindByPredicate([&JobId](const FAshfallActiveJobState& S) { return S.Id.Equals(JobId, ESearchCase::CaseSensitive); });
}

bool FAshfallJobBoardModel::Accept(const FString& JobId, FString& OutMessage)
{
	const FAshfallJobDefinition* Def = CatalogData.FindJob(JobId);
	if (!Def)
	{
		OutMessage = TEXT("That contract is no longer posted on the terminal.");
		return false;
	}
	if (IsActive(JobId))
	{
		OutMessage = FString::Printf(TEXT("'%s' is already active in your journal."), *Def->Title);
		return false;
	}
	if (ActiveList.Num() >= CatalogData.MaxActiveJobs)
	{
		OutMessage = FString::Printf(TEXT("Active contract limit reached (%d/%d). Complete or abandon a contract first."), ActiveList.Num(), CatalogData.MaxActiveJobs);
		return false;
	}
	FAshfallActiveJobState& State = ActiveList.AddDefaulted_GetRef();
	State.Id = Def->Id;
	State.Kills = 0;
	State.bPickupCollected = false;
	OutMessage = FString::Printf(TEXT("Accepted contract: %s (%s)."), *Def->Title, *HardnessTierLabel(Def->Hardness));
	Changed.Broadcast();
	JobAccepted.Broadcast(*Def);
	return true;
}

bool FAshfallJobBoardModel::Abandon(const FString& JobId, FString& OutMessage)
{
	const int32 Idx = ActiveList.IndexOfByPredicate([&JobId](const FAshfallActiveJobState& S) { return S.Id.Equals(JobId, ESearchCase::CaseSensitive); });
	if (Idx == INDEX_NONE)
	{
		OutMessage = TEXT("That contract is not currently active.");
		return false;
	}
	const FAshfallJobDefinition* Def = CatalogData.FindJob(JobId);
	const FString Title = Def ? Def->Title : JobId;
	ActiveList.RemoveAt(Idx);
	OutMessage = FString::Printf(TEXT("Abandoned contract: %s."), *Title);
	Changed.Broadcast();
	return true;
}

bool FAshfallJobBoardModel::MatchesKillTarget(const FString& RequiredDroidId, const FString& KilledDroidId)
{
	if (RequiredDroidId.IsEmpty() || KilledDroidId.IsEmpty()) return false;
	if (RequiredDroidId.Equals(TEXT("any_robot"), ESearchCase::IgnoreCase))
	{
		// Feral machines only: exclude biological wild dogs and human scavengers.
		return !KilledDroidId.Equals(TEXT("CinderHound"), ESearchCase::IgnoreCase)
			&& !KilledDroidId.StartsWith(TEXT("Scavenger"), ESearchCase::IgnoreCase);
	}
	return RequiredDroidId.Equals(KilledDroidId, ESearchCase::IgnoreCase);
}

TArray<FString> FAshfallJobBoardModel::RecordKill(const FString& DroidId)
{
	TArray<FString> Notices;
	bool bAnyChanged = false;
	for (FAshfallActiveJobState& State : ActiveList)
	{
		const FAshfallJobDefinition* Def = CatalogData.FindJob(State.Id);
		if (!Def || Def->RequiredKillCount <= 0 || State.Kills >= Def->RequiredKillCount) continue;
		if (!MatchesKillTarget(Def->RequiredKillDroid, DroidId)) continue;
		++State.Kills;
		bAnyChanged = true;
		if (State.Kills >= Def->RequiredKillCount)
		{
			Notices.Add(FString::Printf(TEXT("%s: hunt quota complete (%d/%d)."), *Def->Title, State.Kills, Def->RequiredKillCount));
		}
		else
		{
			Notices.Add(FString::Printf(TEXT("%s: %d/%d targets eliminated."), *Def->Title, State.Kills, Def->RequiredKillCount));
		}
	}
	if (bAnyChanged) Changed.Broadcast();
	return Notices;
}

bool FAshfallJobBoardModel::MarkPickupCollected(const FString& JobId)
{
	FAshfallActiveJobState* State = ActiveList.FindByPredicate([&JobId](const FAshfallActiveJobState& S) { return S.Id.Equals(JobId, ESearchCase::CaseSensitive); });
	if (!State || State->bPickupCollected) return false;
	State->bPickupCollected = true;
	Changed.Broadcast();
	return true;
}

bool FAshfallJobBoardModel::IsReadyToTurnIn(const FString& JobId, const FAshfallShopModel& Shop) const
{
	const FAshfallJobDefinition* Def = CatalogData.FindJob(JobId);
	const FAshfallActiveJobState* State = FindActive(JobId);
	if (!Def || !State) return false;
	if (Def->RequiredKillCount > 0 && State->Kills < Def->RequiredKillCount) return false;
	if (!Def->RequiredItemId.IsNone() && Def->RequiredItemCount > 0 && Shop.Quantity(Def->RequiredItemId) < Def->RequiredItemCount) return false;
	return true;
}

bool FAshfallJobBoardModel::AnyReadyToTurnIn(const FAshfallShopModel& Shop) const
{
	for (const FAshfallActiveJobState& S : ActiveList)
	{
		if (IsReadyToTurnIn(S.Id, Shop)) return true;
	}
	return false;
}

void FAshfallJobBoardModel::EffectiveRewardItem(const FAshfallJobDefinition& Def, FName& OutItemId, int32& OutCount) const
{
	if (CompletedCount(Def.Id) > 0 && !Def.RepeatRewardItemId.IsNone() && Def.RepeatRewardQuantity > 0)
	{
		OutItemId = Def.RepeatRewardItemId;
		OutCount = Def.RepeatRewardQuantity;
		return;
	}
	OutItemId = Def.RewardItemId;
	OutCount = Def.RewardQuantity;
}

bool FAshfallJobBoardModel::TurnIn(const FString& JobId, FAshfallShopModel& Shop, FAshfallCraftingModel* Crafting, FAshfallLootBook* LootBook,
	int32& OutCredits, FName& OutRewardItem, int32& OutRewardCount, FString& OutMessage)
{
	OutCredits = 0;
	OutRewardItem = NAME_None;
	OutRewardCount = 0;

	const FAshfallJobDefinition* Def = CatalogData.FindJob(JobId);
	const int32 ActiveIdx = ActiveList.IndexOfByPredicate([&JobId](const FAshfallActiveJobState& S) { return S.Id.Equals(JobId, ESearchCase::CaseSensitive); });
	if (!Def || ActiveIdx == INDEX_NONE)
	{
		OutMessage = TEXT("That contract is not currently active.");
		return false;
	}
	const FAshfallActiveJobState& State = ActiveList[ActiveIdx];
	if (Def->RequiredKillCount > 0 && State.Kills < Def->RequiredKillCount)
	{
		OutMessage = FString::Printf(TEXT("Still need %d more elimination(s) for '%s'."), Def->RequiredKillCount - State.Kills, *Def->Title);
		return false;
	}
	if (!Def->RequiredItemId.IsNone() && Def->RequiredItemCount > 0)
	{
		const int32 Have = Shop.Quantity(Def->RequiredItemId);
		if (Have < Def->RequiredItemCount)
		{
			OutMessage = FString::Printf(TEXT("Need %d × %s (%d/%d carried)."),
				Def->RequiredItemCount - Have, *AshfallJobBoardLocal::ItemDisplayName(Shop, Def->RequiredItemId), Have, Def->RequiredItemCount);
			return false;
		}
	}

	FName RewardItem;
	int32 RewardQty = 0;
	EffectiveRewardItem(*Def, RewardItem, RewardQty);

	TArray<FAshfallShopModel::FChange> Changes;
	if (!Def->RequiredItemId.IsNone() && Def->RequiredItemCount > 0)
	{
		Changes.Emplace(Def->RequiredItemId, -Def->RequiredItemCount);
	}
	if (!RewardItem.IsNone() && RewardQty > 0)
	{
		Changes.Emplace(RewardItem, RewardQty);
	}

	FString ApplyError;
	if (!Shop.TryApply(Changes, Def->RewardCredits, ApplyError))
	{
		OutMessage = ApplyError.IsEmpty() ? FString(TEXT("Cannot complete turn-in: clear space in your pack first.")) : ApplyError;
		return false;
	}

	if (!RewardItem.IsNone() && RewardQty > 0)
	{
		if (LootBook) LootBook->MarkCollected(RewardItem);
		if (Crafting) Crafting->Acquire(RewardItem);
	}

	OutCredits = Def->RewardCredits;
	OutRewardItem = RewardItem;
	OutRewardCount = RewardQty;

	ActiveList.RemoveAt(ActiveIdx);
	int32& Count = CompletedCounts.FindOrAdd(Def->Id);
	++Count;
	++TotalCompletedCount;

	if (!RewardItem.IsNone() && RewardQty > 0)
	{
		OutMessage = FString::Printf(TEXT("Contract '%s' paid: +%d cr and %d × %s."),
			*Def->Title, OutCredits, OutRewardCount, *AshfallJobBoardLocal::ItemDisplayName(Shop, OutRewardItem));
	}
	else
	{
		OutMessage = FString::Printf(TEXT("Contract '%s' paid: +%d cr."), *Def->Title, OutCredits);
	}
	Changed.Broadcast();
	return true;
}

void FAshfallJobBoardModel::AddJournalMissions(TArray<FAshfallMission>& OutMissions, const FAshfallShopModel& Shop) const
{
	for (const FAshfallActiveJobState& State : ActiveList)
	{
		const FAshfallJobDefinition* Def = CatalogData.FindJob(State.Id);
		if (!Def) continue;

		FAshfallMission M;
		M.Id = TEXT("job:") + Def->Id;
		M.Title = FString::Printf(TEXT("[%s] %s"), *HardnessName(Def->Hardness), *Def->Title);
		M.Giver = Def->Requester.IsEmpty() ? FString(TEXT("Ward Job Terminal")) : Def->Requester;
		M.Area = Def->Area;
		M.Summary = Def->Brief;
		M.Status = EAshfallMissionStatus::Active;

		FName RewardItem;
		int32 RewardQty = 0;
		EffectiveRewardItem(*Def, RewardItem, RewardQty);
		if (!RewardItem.IsNone() && RewardQty > 0)
		{
			M.Reward = FString::Printf(TEXT("%d cr + %d × %s"), Def->RewardCredits, RewardQty, *AshfallJobBoardLocal::ItemDisplayName(Shop, RewardItem));
		}
		else
		{
			M.Reward = FString::Printf(TEXT("%d cr"), Def->RewardCredits);
		}

		const bool bKillsDone = Def->RequiredKillCount <= 0 || State.Kills >= Def->RequiredKillCount;
		const int32 HaveItem = !Def->RequiredItemId.IsNone() ? Shop.Quantity(Def->RequiredItemId) : 0;
		const bool bItemsDone = Def->RequiredItemId.IsNone() || Def->RequiredItemCount <= 0 || HaveItem >= Def->RequiredItemCount;
		const bool bReady = bKillsDone && bItemsDone;

		if (Def->RequiredKillCount > 0)
		{
			const FString TargetNoun = Def->RequiredKillDroid.Equals(TEXT("CinderHound"), ESearchCase::IgnoreCase)
				? TEXT("wild hounds")
				: (Def->RequiredKillDroid.Equals(TEXT("any_robot"), ESearchCase::IgnoreCase) ? TEXT("feral robots") : Def->RequiredKillDroid);
			M.Step(FString::Printf(TEXT("Eliminate %d %s (%d/%d)."),
				Def->RequiredKillCount, *TargetNoun, FMath::Min(State.Kills, Def->RequiredKillCount), Def->RequiredKillCount), bKillsDone);
		}
		if (!Def->RequiredItemId.IsNone() && Def->RequiredItemCount > 0)
		{
			const FString ItemLabel = AshfallJobBoardLocal::ItemDisplayName(Shop, Def->RequiredItemId);
			if (Def->Kind == EAshfallJobKind::AreaRetrieve)
			{
				M.Step(FString::Printf(TEXT("Recover %s from %s (%d/%d)."),
					*ItemLabel, *Def->Area, FMath::Min(HaveItem, Def->RequiredItemCount), Def->RequiredItemCount), bItemsDone);
			}
			else
			{
				M.Step(FString::Printf(TEXT("Collect %d × %s (%d/%d)."),
					Def->RequiredItemCount, *ItemLabel, FMath::Min(HaveItem, Def->RequiredItemCount), Def->RequiredItemCount), bItemsDone);
			}
		}
		M.Step(TEXT("Turn in contract at any Ward Job Terminal."), false);
		M.MarkCurrent();

		if (bReady)
		{
			M.Objective = TEXT("Return to any Ward courtyard Job Terminal to claim your payout.");
			M.TargetKey = TEXT("job_terminal");
			M.TargetLabel = TEXT("WARD JOB TERMINALS");
		}
		else
		{
			if (Def->RequiredKillCount > 0 && !bKillsDone)
			{
				M.Objective = FString::Printf(TEXT("Hunt targets in %s (%d/%d)."), *Def->Area, State.Kills, Def->RequiredKillCount);
			}
			else
			{
				M.Objective = FString::Printf(TEXT("Gather %s (%d/%d)."),
					*AshfallJobBoardLocal::ItemDisplayName(Shop, Def->RequiredItemId),
					FMath::Min(HaveItem, Def->RequiredItemCount), Def->RequiredItemCount);
			}
			M.TargetKey = Def->TargetKey;
			M.TargetLabel = Def->TargetLabel.IsEmpty() ? Def->Area.ToUpper() : Def->TargetLabel;
		}
		OutMissions.Add(MoveTemp(M));
	}
}

TSharedRef<FJsonObject> FAshfallJobBoardModel::Capture() const
{
	TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetNumberField(TEXT("totalCompleted"), TotalCompletedCount);

	TArray<TSharedPtr<FJsonValue>> ActiveArr;
	for (const FAshfallActiveJobState& S : ActiveList)
	{
		TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("id"), S.Id);
		Row->SetNumberField(TEXT("kills"), S.Kills);
		Row->SetBoolField(TEXT("pickupCollected"), S.bPickupCollected);
		ActiveArr.Add(MakeShared<FJsonValueObject>(Row));
	}
	Out->SetArrayField(TEXT("active"), ActiveArr);

	TSharedRef<FJsonObject> CountsObj = MakeShared<FJsonObject>();
	TArray<FString> Keys;
	CompletedCounts.GetKeys(Keys);
	Keys.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	for (const FString& K : Keys)
	{
		if (const int32* V = CompletedCounts.Find(K); V && *V > 0)
		{
			CountsObj->SetNumberField(K, *V);
		}
	}
	Out->SetObjectField(TEXT("completedCounts"), CountsObj);
	return Out;
}

void FAshfallJobBoardModel::Apply(const TSharedPtr<FJsonObject>& Object)
{
	ActiveList.Reset();
	CompletedCounts.Reset();
	TotalCompletedCount = 0;
	if (!Object.IsValid())
	{
		Changed.Broadcast();
		return;
	}
	TotalCompletedCount = FMath::Max(0, AshfallJson::GetInt(Object, TEXT("totalCompleted"), 0));
	for (const TSharedPtr<FJsonObject>& Row : AshfallJson::GetObjectArray(Object, TEXT("active")))
	{
		const FString Id = AshfallJson::GetString(Row, TEXT("id"));
		if (Id.IsEmpty() || !CatalogData.FindJob(Id) || IsActive(Id)) continue;
		if (ActiveList.Num() >= CatalogData.MaxActiveJobs) break;
		FAshfallActiveJobState& S = ActiveList.AddDefaulted_GetRef();
		S.Id = Id;
		S.Kills = FMath::Max(0, AshfallJson::GetInt(Row, TEXT("kills"), 0));
		S.bPickupCollected = AshfallJson::GetBool(Row, TEXT("pickupCollected"), false);
	}
	if (const TSharedPtr<FJsonObject> CountsObj = AshfallJson::GetObject(Object, TEXT("completedCounts")))
	{
		int32 Sum = 0;
		for (const auto& Pair : CountsObj->Values)
		{
			const FString JobKey(Pair.Key);
			if (!CatalogData.FindJob(JobKey) || !Pair.Value.IsValid() || Pair.Value->Type != EJson::Number) continue;
			const int32 V = FMath::Max(0, FMath::RoundToInt(Pair.Value->AsNumber()));
			if (V > 0)
			{
				CompletedCounts.Add(JobKey, V);
				Sum += V;
			}
		}
		TotalCompletedCount = FMath::Max(TotalCompletedCount, Sum);
	}
	Changed.Broadcast();
}

FString FAshfallJobBoardModel::HardnessName(EAshfallJobHardness Hardness)
{
	switch (Hardness)
	{
	case EAshfallJobHardness::Hazardous: return TEXT("Hazardous");
	case EAshfallJobHardness::HighRisk:  return TEXT("High Risk");
	case EAshfallJobHardness::Extreme:   return TEXT("Extreme");
	default:                             return TEXT("Routine");
	}
}

FString FAshfallJobBoardModel::HardnessTierLabel(EAshfallJobHardness Hardness)
{
	switch (Hardness)
	{
	case EAshfallJobHardness::Hazardous: return TEXT("HAZARD II · HAZARDOUS");
	case EAshfallJobHardness::HighRisk:  return TEXT("HAZARD III · HIGH RISK");
	case EAshfallJobHardness::Extreme:   return TEXT("HAZARD IV · EXTREME");
	default:                             return TEXT("HAZARD I · ROUTINE");
	}
}

FString FAshfallJobBoardModel::KindLabel(EAshfallJobKind Kind)
{
	switch (Kind)
	{
	case EAshfallJobKind::HuntAndCollect: return TEXT("WILDLIFE & MACHINE HUNT");
	case EAshfallJobKind::AreaRetrieve:   return TEXT("AREA PART RETRIEVAL");
	default:                              return TEXT("SALVAGE QUOTA");
	}
}
