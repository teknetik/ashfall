#include "Game/AshfallFieldOrderSet.h"

#include "Game/AshfallJson.h"

const TCHAR* LexToString(EAshfallFieldOrderGoal Goal)
{
	switch (Goal)
	{
	case EAshfallFieldOrderGoal::FitMod: return TEXT("FitMod");
	case EAshfallFieldOrderGoal::CollectItem: return TEXT("CollectItem");
	case EAshfallFieldOrderGoal::CraftFromGroup: return TEXT("CraftFromGroup");
	case EAshfallFieldOrderGoal::CraftItem: return TEXT("CraftItem");
	case EAshfallFieldOrderGoal::ProveItem: return TEXT("ProveItem");
	case EAshfallFieldOrderGoal::Deliver: return TEXT("Deliver");
	}
	return TEXT("FitMod");
}

bool AshfallTryParseFieldOrderGoal(const FString& Text, EAshfallFieldOrderGoal& OutGoal)
{
	for (int32 Index = 0; Index <= static_cast<int32>(EAshfallFieldOrderGoal::Deliver); ++Index)
	{
		const EAshfallFieldOrderGoal Goal = static_cast<EAshfallFieldOrderGoal>(Index);
		if (Text.Equals(LexToString(Goal), ESearchCase::CaseSensitive))
		{
			OutGoal = Goal;
			return true;
		}
	}
	if (!Text.IsEmpty() && Text.IsNumeric())
	{
		const int32 Value = FCString::Atoi(*Text);
		if (Value >= 0 && Value <= static_cast<int32>(EAshfallFieldOrderGoal::Deliver))
		{
			OutGoal = static_cast<EAshfallFieldOrderGoal>(Value);
			return true;
		}
	}
	return false;
}

namespace
{
	/** An enum field as a name or a Unity-style number. */
	FString EnumText(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		const TSharedPtr<FJsonValue> Value = Object.IsValid() ? Object->TryGetField(Field) : nullptr;
		if (!Value.IsValid() || Value->IsNull()) return FString();
		double Number = 0;
		if (Value->Type == EJson::Number && Value->TryGetNumber(Number)) return FString::FromInt(static_cast<int32>(Number));
		FString Text;
		return Value->TryGetString(Text) ? Text : FString();
	}

	EAshfallRecipeGroup ParseRecipeGroup(const FString& Text)
	{
		for (int32 Index = 0; Index <= static_cast<int32>(EAshfallRecipeGroup::ArmourMod); ++Index)
		{
			const EAshfallRecipeGroup Group = static_cast<EAshfallRecipeGroup>(Index);
			if (Text.Equals(LexToString(Group), ESearchCase::CaseSensitive)) return Group;
		}
		if (!Text.IsEmpty() && Text.IsNumeric())
		{
			const int32 Value = FCString::Atoi(*Text);
			if (Value >= 0 && Value <= static_cast<int32>(EAshfallRecipeGroup::ArmourMod)) return static_cast<EAshfallRecipeGroup>(Value);
		}
		return EAshfallRecipeGroup::Component;
	}

	TArray<FAshfallItemStack> Stacks(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallItemStack> Result;
		for (const TSharedPtr<FJsonObject>& Row : AshfallJson::GetObjectArray(Object, Field))
		{
			const FString Id = AshfallJson::GetString(Row, TEXT("itemId"));
			Result.Emplace(Id.IsEmpty() ? FName() : FName(*Id), AshfallJson::GetInt(Row, TEXT("quantity")));
		}
		return Result;
	}

	FName ItemId(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		const FString Id = AshfallJson::GetString(Object, Field);
		return Id.IsEmpty() ? FName() : FName(*Id);
	}
}

FAshfallFieldOrder FAshfallFieldOrder::FromJson(const TSharedPtr<FJsonObject>& O)
{
	using namespace AshfallJson;
	FAshfallFieldOrder R;
	R.Id = GetString(O, TEXT("id"));
	R.Title = GetString(O, TEXT("title"));
	AshfallTryParseFieldOrderGoal(EnumText(O, TEXT("goal")), R.Goal);
	R.TargetItemId = ItemId(O, TEXT("targetItemId"));
	R.TargetGroup = ParseRecipeGroup(EnumText(O, TEXT("targetGroup")));
	R.bRequireTestFire = GetBool(O, TEXT("requireTestFire"));
	R.ActivateEncounter = GetString(O, TEXT("activateEncounter"));
	R.Guidance = GetString(O, TEXT("guidance"));
	R.IdentifyBrief = GetString(O, TEXT("identifyBrief"));
	R.IdentifyGuidance = GetString(O, TEXT("identifyGuidance"));
	R.ReportTo = GetString(O, TEXT("reportTo"));
	R.ReportBrief = GetString(O, TEXT("reportBrief"));
	R.ReportGuidance = GetString(O, TEXT("reportGuidance"));
	R.Brief = GetString(O, TEXT("brief"));
	R.TestFireShots = GetInt(O, TEXT("testFireShots"), R.TestFireShots);
	R.TestFireTightDegrees = static_cast<float>(GetNumber(O, TEXT("testFireTightDegrees"), R.TestFireTightDegrees));
	R.TestFireLine = GetString(O, TEXT("testFireLine"));
	R.TestFireTightLine = GetString(O, TEXT("testFireTightLine"));
	R.TestFirePoorLine = GetString(O, TEXT("testFirePoorLine"));
	R.TestFireAt = GetVector3(O, TEXT("testFireAt"));
	R.TestFireRadius = static_cast<float>(GetNumber(O, TEXT("testFireRadius"), R.TestFireRadius));
	R.TestFireBrief = GetString(O, TEXT("testFireBrief"));
	R.TestFireStep = GetString(O, TEXT("testFireStep"));
	R.TestFireLabel = GetString(O, TEXT("testFireLabel"));
	R.TestFireVoice = GetString(O, TEXT("testFireVoice"));
	R.TestFireTightVoice = GetString(O, TEXT("testFireTightVoice"));
	R.TestFirePoorVoice = GetString(O, TEXT("testFirePoorVoice"));
	R.CompleteVoice = GetString(O, TEXT("completeVoice"));
	R.StartVoice = GetString(O, TEXT("startVoice"));
	R.ProofCrackVoice = GetString(O, TEXT("proofCrackVoice"));
	R.StartLine = GetString(O, TEXT("startLine"));
	R.CompleteLine = GetString(O, TEXT("completeLine"));
	R.bUrgentStart = GetBool(O, TEXT("urgentStart"));
	R.EngageLine = GetString(O, TEXT("engageLine"));
	R.Speaker = GetString(O, TEXT("speaker"), R.Speaker);
	R.ProofHits = GetInt(O, TEXT("proofHits"), R.ProofHits);
	R.ProofCrackAt = GetInt(O, TEXT("proofCrackAt"), R.ProofCrackAt);
	R.RepairRecipeId = GetString(O, TEXT("repairRecipeId"));
	R.ProofFlag = GetString(O, TEXT("proofFlag"));
	R.ProofCrackLine = GetString(O, TEXT("proofCrackLine"));
	R.StartItems = Stacks(O, TEXT("startItems"));
	R.StartItemsNotice = GetString(O, TEXT("startItemsNotice"));
	R.bReportFirst = GetBool(O, TEXT("reportFirst"));
	R.PickupFrom = GetString(O, TEXT("pickupFrom"));
	R.PickupBrief = GetString(O, TEXT("pickupBrief"));
	R.PickupGuidance = GetString(O, TEXT("pickupGuidance"));
	R.DeliverQuantity = GetInt(O, TEXT("deliverQuantity"), R.DeliverQuantity);
	R.AvailableAfter = GetString(O, TEXT("availableAfter"));
	R.RewardCredits = GetInt(O, TEXT("rewardCredits"));
	R.RewardItems = Stacks(O, TEXT("rewardItems"));
	R.RewardRecipes = GetStringArray(O, TEXT("rewardRecipes"));
	return R;
}

const FAshfallStationGuidance* FAshfallFieldOrderSet::Station(const FString& StationId) const
{
	for (const FAshfallStationGuidance& G : StationGuidance)
	{
		if (G.StationId.Equals(StationId, ESearchCase::CaseSensitive)) return &G;
	}
	return nullptr;
}

FString FAshfallFieldOrderSet::BenchFormatFor(const FString& StationId) const
{
	const FAshfallStationGuidance* G = Station(StationId);
	return G && !G->BenchFormat.IsEmpty() ? G->BenchFormat : BenchFormat;
}

FString FAshfallFieldOrderSet::BenchStepFormatFor(const FString& StationId) const
{
	const FAshfallStationGuidance* G = Station(StationId);
	return G && !G->BenchStepFormat.IsEmpty() ? G->BenchStepFormat : BenchStepFormat;
}

FString FAshfallFieldOrderSet::GuidanceFor(const FString& StationId) const
{
	for (const FAshfallStationGuidance& G : StationGuidance)
	{
		if (!G.Key.IsEmpty() && G.StationId.Equals(StationId, ESearchCase::CaseSensitive)) return G.Key;
	}
	return TEXT("fabricator");
}

const FAshfallFieldOrder* FAshfallFieldOrderSet::FindOrder(const FString& OrderId) const
{
	return Orders.FindByPredicate([&OrderId](const FAshfallFieldOrder& O) { return O.Id.Equals(OrderId, ESearchCase::CaseSensitive); });
}

const FAshfallFieldOrder* FAshfallFieldOrderSet::FindErrand(const FString& ErrandId) const
{
	return Errands.FindByPredicate([&ErrandId](const FAshfallFieldOrder& O) { return O.Id.Equals(ErrandId, ESearchCase::CaseSensitive); });
}

int32 FAshfallFieldOrderSet::IndexOfOrder(const FAshfallFieldOrder* Order) const
{
	if (!Order || Orders.Num() == 0) return INDEX_NONE;
	const FAshfallFieldOrder* First = Orders.GetData();
	return Order >= First && Order < First + Orders.Num() ? static_cast<int32>(Order - First) : INDEX_NONE;
}

bool FAshfallFieldOrderSet::IsErrand(const FAshfallFieldOrder* Order) const
{
	if (!Order || Errands.Num() == 0) return false;
	const FAshfallFieldOrder* First = Errands.GetData();
	return Order >= First && Order < First + Errands.Num();
}

bool FAshfallFieldOrderSet::FromJson(const TSharedPtr<FJsonObject>& O, FAshfallFieldOrderSet& OutSet, FString& OutError)
{
	using namespace AshfallJson;
	if (!O.IsValid())
	{
		OutError = TEXT("no object");
		return false;
	}
	const FString SchemaText = GetString(O, TEXT("schema"));
	if (!SchemaText.IsEmpty() && !SchemaText.Equals(Schema, ESearchCase::CaseSensitive))
	{
		OutError = FString::Printf(TEXT("unexpected schema %s"), *SchemaText);
		return false;
	}
	FAshfallFieldOrderSet R;
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(O, TEXT("orders"))) R.Orders.Add(FAshfallFieldOrder::FromJson(Row));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(O, TEXT("errands"))) R.Errands.Add(FAshfallFieldOrder::FromJson(Row));
	R.GatherFormat = GetString(O, TEXT("gatherFormat"), R.GatherFormat);
	R.FabricateFormat = GetString(O, TEXT("fabricateFormat"), R.FabricateFormat);
	R.BenchFormat = GetString(O, TEXT("benchFormat"), R.BenchFormat);
	R.BenchStepFormat = GetString(O, TEXT("benchStepFormat"), R.BenchStepFormat);
	R.FitFormat = GetString(O, TEXT("fitFormat"), R.FitFormat);
	R.TestFireFormat = GetString(O, TEXT("testFireFormat"), R.TestFireFormat);
	R.CollectFormat = GetString(O, TEXT("collectFormat"), R.CollectFormat);
	R.CraftGroupFormat = GetString(O, TEXT("craftGroupFormat"), R.CraftGroupFormat);
	R.InputFormat = GetString(O, TEXT("inputFormat"), R.InputFormat);
	R.InputSeparator = GetString(O, TEXT("inputSeparator"), R.InputSeparator);
	R.FreePlayObjective = GetString(O, TEXT("freePlayObjective"), R.FreePlayObjective);
	R.FreePlayGuidance = GetString(O, TEXT("freePlayGuidance"));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(O, TEXT("stationGuidance")))
	{
		FAshfallStationGuidance G;
		G.StationId = GetString(Row, TEXT("stationId"));
		G.Key = GetString(Row, TEXT("key"));
		G.BenchFormat = GetString(Row, TEXT("benchFormat"));
		G.BenchStepFormat = GetString(Row, TEXT("benchStepFormat"));
		R.StationGuidance.Add(G);
	}
	R.Introduced = GetStringArray(O, TEXT("introduced"));
	R.ProveFormat = GetString(O, TEXT("proveFormat"), R.ProveFormat);
	R.RepairFormat = GetString(O, TEXT("repairFormat"), R.RepairFormat);
	R.ProveStepFormat = GetString(O, TEXT("proveStepFormat"), R.ProveStepFormat);
	R.NextLineDelay = static_cast<float>(GetNumber(O, TEXT("nextLineDelay"), R.NextLineDelay));
	OutSet = MoveTemp(R);
	return true;
}

bool FAshfallFieldOrderSet::Parse(const FString& JsonText, FAshfallFieldOrderSet& OutSet, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	if (!AshfallJson::ParseObject(JsonText, Object, OutError)) return false;
	return FromJson(Object, OutSet, OutError);
}

bool FAshfallFieldOrderSet::LoadFile(const FString& Path, FAshfallFieldOrderSet& OutSet, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	if (!AshfallJson::LoadObjectFile(Path, Object, OutError)) return false;
	if (!FromJson(Object, OutSet, OutError))
	{
		OutError = FString::Printf(TEXT("%s: %s"), *Path, *OutError);
		return false;
	}
	return true;
}
