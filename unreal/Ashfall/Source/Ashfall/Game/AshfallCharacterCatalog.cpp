#include "Game/AshfallCharacterCatalog.h"

#include "Game/AshfallJson.h"

namespace AshfallCraftQuality
{
	FString ToString(EAshfallCraftQuality Quality)
	{
		switch (Quality)
		{
		case EAshfallCraftQuality::Rough: return TEXT("Rough");
		case EAshfallCraftQuality::Fine: return TEXT("Fine");
		default: return TEXT("Standard");
		}
	}
}

namespace AshfallCharacterJson
{
	using namespace AshfallJson;

	static FName ItemName(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		const FString Text = GetString(Object, Field);
		return Text.IsEmpty() ? NAME_None : FName(*Text);
	}

	static TArray<FAshfallCharacterDependency> Dependencies(const TSharedPtr<FJsonObject>& Object)
	{
		TArray<FAshfallCharacterDependency> Out;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("dependencies")))
		{
			FAshfallCharacterDependency D;
			D.Stat = GetString(Row, TEXT("stat"));
			D.Factor = float(GetNumber(Row, TEXT("factor")));
			Out.Add(D);
		}
		return Out;
	}

	static TArray<FAshfallCharacterModifier> Modifiers(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallCharacterModifier> Out;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			FAshfallCharacterModifier M;
			M.Stat = GetString(Row, TEXT("stat"));
			M.Flat = float(GetNumber(Row, TEXT("flat")));
			M.Percent = float(GetNumber(Row, TEXT("percent")));
			Out.Add(M);
		}
		return Out;
	}

	static TArray<FAshfallCharacterRequirement> Requirements(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallCharacterRequirement> Out;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			FAshfallCharacterRequirement R;
			R.Stat = GetString(Row, TEXT("stat"));
			R.Minimum = float(GetNumber(Row, TEXT("minimum")));
			Out.Add(R);
		}
		return Out;
	}

	static TArray<FAshfallCharacterCarryMount> Mounts(const TSharedPtr<FJsonObject>& Object)
	{
		TArray<FAshfallCharacterCarryMount> Out;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("carryMounts")))
		{
			FAshfallCharacterCarryMount M;
			M.Type = GetString(Row, TEXT("type"));
			M.Count = GetInt(Row, TEXT("count"), 1);
			Out.Add(M);
		}
		return Out;
	}

	static EAshfallImplantTier Tier(const TSharedPtr<FJsonObject>& Object)
	{
		static const TCHAR* Names[] = { TEXT("Improvised"), TEXT("Civilian"), TEXT("Industrial"), TEXT("Corporate"), TEXT("Military"), TEXT("Experimental") };
		const TSharedPtr<FJsonValue> Value = Object.IsValid() ? Object->TryGetField(TEXT("tier")) : nullptr;
		if (!Value.IsValid())
		{
			return EAshfallImplantTier::Improvised;
		}
		if (Value->Type == EJson::Number)
		{
			return EAshfallImplantTier(FMath::Clamp(int32(Value->AsNumber()), 0, 5));
		}
		const FString Text = Value->AsString();
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Names); ++Index)
		{
			if (Text.Equals(Names[Index], ESearchCase::CaseSensitive))
			{
				return EAshfallImplantTier(Index);
			}
		}
		return EAshfallImplantTier::Improvised;
	}

	static TArray<FAshfallCountEntry> Counts(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallCountEntry> Out;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			FAshfallCountEntry E;
			E.Id = GetString(Row, TEXT("id"));
			E.Count = GetInt(Row, TEXT("count"));
			Out.Add(E);
		}
		return Out;
	}
}

const FAshfallCharacterEquipment* FAshfallCharacterCatalog::FindEquipment(FName ItemId) const
{
	return ItemId.IsNone() ? nullptr : Equipment.FindByPredicate([ItemId](const FAshfallCharacterEquipment& E) { return E.ItemId == ItemId; });
}

FAshfallCharacterEquipment* FAshfallCharacterCatalog::FindEquipment(FName ItemId)
{
	return ItemId.IsNone() ? nullptr : Equipment.FindByPredicate([ItemId](const FAshfallCharacterEquipment& E) { return E.ItemId == ItemId; });
}

const FAshfallCharacterModification* FAshfallCharacterCatalog::FindModification(FName ItemId) const
{
	return ItemId.IsNone() ? nullptr : Modifications.FindByPredicate([ItemId](const FAshfallCharacterModification& M) { return M.ItemId == ItemId; });
}

FAshfallCharacterModification* FAshfallCharacterCatalog::FindModification(FName ItemId)
{
	return ItemId.IsNone() ? nullptr : Modifications.FindByPredicate([ItemId](const FAshfallCharacterModification& M) { return M.ItemId == ItemId; });
}

const FAshfallCharacterCarryItem* FAshfallCharacterCatalog::CarryItem(FName ItemId) const
{
	return ItemId.IsNone() ? nullptr : CarryItems.FindByPredicate([ItemId](const FAshfallCharacterCarryItem& C) { return C.ItemId == ItemId; });
}

FString FAshfallCharacterCatalog::Label(const FString& Id) const
{
	auto Same = [&Id](const FString& Other) { return Other.Equals(Id, ESearchCase::CaseSensitive); };
	if (const FAshfallCharacterAttribute* A = Attributes.FindByPredicate([&](const FAshfallCharacterAttribute& X) { return Same(X.Id); }))
	{
		return A->Label;
	}
	if (const FAshfallCharacterSkill* S = Skills.FindByPredicate([&](const FAshfallCharacterSkill& X) { return Same(X.Id); }))
	{
		return S->Label;
	}
	if (const FAshfallCharacterDerivedStat* D = DerivedStats.FindByPredicate([&](const FAshfallCharacterDerivedStat& X) { return Same(X.Id); }))
	{
		return D->Label;
	}
	return Id;
}

float FAshfallCharacterCatalog::Weight(FName ItemId) const
{
	float Value = DefaultItemWeight;
	if (const FAshfallCharacterEquipment* E = FindEquipment(ItemId))
	{
		Value = E->Weight;
	}
	else if (const FAshfallCharacterItemWeight* W = ItemWeights.FindByPredicate([ItemId](const FAshfallCharacterItemWeight& X) { return X.ItemId == ItemId; }))
	{
		Value = W->Weight;
	}
	return FMath::Max(0.f, Value);
}

bool FAshfallCharacterCatalog::ParseJson(const FString& JsonText, FAshfallCharacterCatalog& OutCatalog, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	return AshfallJson::ParseObject(JsonText, Object, OutError) && FromJson(Object, OutCatalog, OutError);
}

bool FAshfallCharacterCatalog::LoadFile(const FString& Path, FAshfallCharacterCatalog& OutCatalog, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	return AshfallJson::LoadObjectFile(Path, Object, OutError) && FromJson(Object, OutCatalog, OutError);
}

bool FAshfallCharacterCatalog::FromJson(const TSharedPtr<FJsonObject>& Object, FAshfallCharacterCatalog& OutCatalog, FString& OutError)
{
	using namespace AshfallJson;
	using namespace AshfallCharacterJson;
	OutCatalog = FAshfallCharacterCatalog();
	if (!Object.IsValid())
	{
		OutError = TEXT("character catalog: no object");
		return false;
	}
	FAshfallCharacterCatalog& C = OutCatalog;
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("attributes")))
	{
		FAshfallCharacterAttribute A;
		A.Id = GetString(Row, TEXT("id"));
		A.Label = GetString(Row, TEXT("label"));
		A.Initial = GetInt(Row, TEXT("initial"), 10);
		A.Maximum = GetInt(Row, TEXT("maximum"), 100);
		A.Cost = GetInt(Row, TEXT("cost"), 1);
		C.Attributes.Add(A);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("skills")))
	{
		FAshfallCharacterSkill S;
		S.Id = GetString(Row, TEXT("id"));
		S.Label = GetString(Row, TEXT("label"));
		S.Category = GetString(Row, TEXT("category"));
		S.Initial = GetInt(Row, TEXT("initial"));
		S.Maximum = GetInt(Row, TEXT("maximum"), 1200);
		S.Cost = GetInt(Row, TEXT("cost"), 1);
		S.TrainingStep = GetInt(Row, TEXT("trainingStep"), 5);
		S.Dependencies = Dependencies(Row);
		C.Skills.Add(S);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("derivedStats")))
	{
		FAshfallCharacterDerivedStat D;
		D.Id = GetString(Row, TEXT("id"));
		D.Label = GetString(Row, TEXT("label"));
		D.Unit = GetString(Row, TEXT("unit"));
		D.Initial = float(GetNumber(Row, TEXT("initial")));
		D.PerLevel = float(GetNumber(Row, TEXT("perLevel")));
		D.Minimum = float(GetNumber(Row, TEXT("minimum")));
		D.Maximum = float(GetNumber(Row, TEXT("maximum"), 100000.0));
		D.Dependencies = Dependencies(Row);
		C.DerivedStats.Add(D);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("slots")))
	{
		FAshfallCharacterSlot S;
		S.Id = GetString(Row, TEXT("id"));
		S.Label = GetString(Row, TEXT("label"));
		S.Section = GetString(Row, TEXT("section"));
		S.CoreEquipment = ItemName(Row, TEXT("coreEquipment"));
		S.CoreModifiers = Modifiers(Row, TEXT("coreModifiers"));
		C.Slots.Add(S);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("equipment")))
	{
		FAshfallCharacterEquipment E;
		E.ItemId = ItemName(Row, TEXT("itemId"));
		E.Slots = GetStringArray(Row, TEXT("slots"));
		E.Tier = Tier(Row);
		E.OpticCombatLink = GetBool(Row, TEXT("opticCombatLink"));
		E.UpgradeLevel = GetInt(Row, TEXT("upgradeLevel"));
		E.Weight = float(GetNumber(Row, TEXT("weight")));
		for (const TSharedPtr<FJsonObject>& SocketRow : GetObjectArray(Row, TEXT("modificationSockets")))
		{
			FAshfallCharacterModificationSocket Socket;
			Socket.Id = GetString(SocketRow, TEXT("id"));
			Socket.Label = GetString(SocketRow, TEXT("label"));
			Socket.Type = GetString(SocketRow, TEXT("type"));
			E.ModificationSockets.Add(Socket);
		}
		E.Requirements = Requirements(Row, TEXT("requirements"));
		E.OperatingRequirements = Requirements(Row, TEXT("operatingRequirements"));
		E.Modifiers = Modifiers(Row, TEXT("modifiers"));
		E.InstallationFacility = GetString(Row, TEXT("installationFacility"));
		E.UpgradeToItemId = ItemName(Row, TEXT("upgradeToItemId"));
		E.UpgradeIngredients = Counts(Row, TEXT("upgradeIngredients"));
		E.UpgradeCredits = GetInt(Row, TEXT("upgradeCredits"));
		E.ComfortableStrength = float(GetNumber(Row, TEXT("comfortableStrength")));
		E.ComfortableEndurance = float(GetNumber(Row, TEXT("comfortableEndurance")));
		E.MovementPenalty = float(GetNumber(Row, TEXT("movementPenalty")));
		E.StaminaPenalty = float(GetNumber(Row, TEXT("staminaPenalty")));
		E.CarryMounts = Mounts(Row);
		C.Equipment.Add(E);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("modifications")))
	{
		FAshfallCharacterModification M;
		M.ItemId = ItemName(Row, TEXT("itemId"));
		M.Slots = GetStringArray(Row, TEXT("slots"));
		M.SocketTypes = GetStringArray(Row, TEXT("socketTypes"));
		M.Requirements = Requirements(Row, TEXT("requirements"));
		M.OperatingRequirements = Requirements(Row, TEXT("operatingRequirements"));
		M.Modifiers = Modifiers(Row, TEXT("modifiers"));
		M.CarryMounts = Mounts(Row);
		C.Modifications.Add(M);
	}
	C.BasePackSlots = GetInt(Object, TEXT("basePackSlots"), 24);
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("itemWeights")))
	{
		FAshfallCharacterItemWeight W;
		W.ItemId = ItemName(Row, TEXT("itemId"));
		W.Weight = float(GetNumber(Row, TEXT("weight")));
		C.ItemWeights.Add(W);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("initialEquipment")))
	{
		FAshfallSlotEntry E;
		E.Slot = GetString(Row, TEXT("slot"));
		E.ItemId = ItemName(Row, TEXT("itemId"));
		E.Quality = GetString(Row, TEXT("quality"));
		C.InitialEquipment.Add(E);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("initialModifications")))
	{
		FAshfallCharacterModificationEntry E;
		E.Slot = GetString(Row, TEXT("slot"));
		E.ItemId = ItemName(Row, TEXT("itemId"));
		E.SocketIndex = GetInt(Row, TEXT("socketIndex"));
		C.InitialModifications.Add(E);
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("carryItems")))
	{
		FAshfallCharacterCarryItem Item;
		Item.ItemId = ItemName(Row, TEXT("itemId"));
		Item.Mounts = GetStringArray(Row, TEXT("mounts"));
		C.CarryItems.Add(Item);
	}
	C.InitialAttributePoints = GetInt(Object, TEXT("initialAttributePoints"), 4);
	C.InitialSkillPoints = GetInt(Object, TEXT("initialSkillPoints"), 20);
	C.AttributePointsPerLevel = GetInt(Object, TEXT("attributePointsPerLevel"), 2);
	C.SkillPointsPerLevel = GetInt(Object, TEXT("skillPointsPerLevel"), 10);
	C.InitialSkillCap = GetInt(Object, TEXT("initialSkillCap"), 25);
	C.SkillCapPerAttribute = float(GetNumber(Object, TEXT("skillCapPerAttribute"), 10.0));
	C.ExperiencePerLevel = GetInt(Object, TEXT("experiencePerLevel"), 100);
	C.ArmourAbsorptionPerPoint = float(GetNumber(Object, TEXT("armourAbsorptionPerPoint"), 0.2));
	C.ArmourMinFraction = float(GetNumber(Object, TEXT("armourMinFraction"), 0.25));
	C.ArmourQualityStep = float(GetNumber(Object, TEXT("armourQualityStep"), 0.1));
	C.DefaultItemWeight = float(GetNumber(Object, TEXT("defaultItemWeight"), 0.1));
	return true;
}
