#include "Game/AshfallCraftingCatalog.h"

#include "Game/AshfallJson.h"
#include "Misc/FileHelper.h"

bool AshfallTryParseCraftQuality(const FString& Text, EAshfallCraftQuality& OutQuality)
{
	if (Text.Equals(TEXT("Rough"), ESearchCase::CaseSensitive)) { OutQuality = EAshfallCraftQuality::Rough; return true; }
	if (Text.Equals(TEXT("Standard"), ESearchCase::CaseSensitive)) { OutQuality = EAshfallCraftQuality::Standard; return true; }
	if (Text.Equals(TEXT("Fine"), ESearchCase::CaseSensitive)) { OutQuality = EAshfallCraftQuality::Fine; return true; }
	return false;
}

const TCHAR* LexToString(EAshfallRecipeGroup Group)
{
	switch (Group)
	{
	case EAshfallRecipeGroup::Component: return TEXT("Component");
	case EAshfallRecipeGroup::MarkI: return TEXT("MarkI");
	case EAshfallRecipeGroup::MarkII: return TEXT("MarkII");
	case EAshfallRecipeGroup::Weapon: return TEXT("Weapon");
	case EAshfallRecipeGroup::WeaponMod: return TEXT("WeaponMod");
	case EAshfallRecipeGroup::Armour: return TEXT("Armour");
	case EAshfallRecipeGroup::Gear: return TEXT("Gear");
	case EAshfallRecipeGroup::ArmourMod: return TEXT("ArmourMod");
	case EAshfallRecipeGroup::Vehicle: return TEXT("Vehicle");
	case EAshfallRecipeGroup::Implant: return TEXT("Implant");
	}
	return TEXT("Component");
}

static EAshfallRecipeGroup ParseGroup(const FString& Text)
{
	for (uint8 Index = 0; Index <= uint8(EAshfallRecipeGroup::Implant); ++Index)
	{
		if (Text.Equals(LexToString(EAshfallRecipeGroup(Index)), ESearchCase::CaseSensitive))
		{
			return EAshfallRecipeGroup(Index);
		}
	}
	// Unity also serializes enums as their numbers.
	return Text.IsNumeric() ? EAshfallRecipeGroup(FMath::Clamp(FCString::Atoi(*Text), 0, int32(EAshfallRecipeGroup::Implant))) : EAshfallRecipeGroup::Component;
}

// ---- Weapon stats --------------------------------------------------------------------------------------------------

const TArray<FString>& FAshfallWeaponStats::Ids()
{
	static const TArray<FString> Values = { TEXT("damage"), TEXT("fireInterval"), TEXT("range"), TEXT("recoil"), TEXT("nanoMax"),
		TEXT("nanoPerShot"), TEXT("nanoRegen"), TEXT("aimAssist"), TEXT("accuracy"), TEXT("spread"), TEXT("criticalChance"),
		TEXT("criticalMultiplier"), TEXT("projectileVelocity"), TEXT("reloadTime"), TEXT("heatGeneration"), TEXT("cooling"),
		TEXT("durability"), TEXT("armourPenetration"), TEXT("sway"), TEXT("sideKick"), TEXT("recovery"), TEXT("scatterGrowth") };
	return Values;
}

int32 FAshfallWeaponStats::IndexOf(const FString& Id)
{
	const TArray<FString>& All = Ids();
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (All[Index].Equals(Id, ESearchCase::CaseSensitive))
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

float FAshfallWeaponStats::Get(int32 Index) const
{
	switch (Index)
	{
	case 0: return Damage; case 1: return FireInterval; case 2: return Range; case 3: return Recoil; case 4: return NanoMax;
	case 5: return NanoPerShot; case 6: return NanoRegen; case 7: return AimAssist; case 8: return Accuracy; case 9: return Spread;
	case 10: return CriticalChance; case 11: return CriticalMultiplier; case 12: return ProjectileVelocity; case 13: return ReloadTime;
	case 14: return HeatGeneration; case 15: return Cooling; case 16: return Durability; case 17: return ArmourPenetration;
	case 18: return Sway; case 19: return SideKick; case 20: return Recovery; case 21: return ScatterGrowth;
	default: checkf(false, TEXT("Weapon stat index %d out of range"), Index); return 0.f;
	}
}

void FAshfallWeaponStats::Set(int32 Index, float Value)
{
	switch (Index)
	{
	case 0: Damage = Value; break; case 1: FireInterval = Value; break; case 2: Range = Value; break; case 3: Recoil = Value; break;
	case 4: NanoMax = Value; break; case 5: NanoPerShot = Value; break; case 6: NanoRegen = Value; break; case 7: AimAssist = Value; break;
	case 8: Accuracy = Value; break; case 9: Spread = Value; break; case 10: CriticalChance = Value; break;
	case 11: CriticalMultiplier = Value; break; case 12: ProjectileVelocity = Value; break; case 13: ReloadTime = Value; break;
	case 14: HeatGeneration = Value; break; case 15: Cooling = Value; break; case 16: Durability = Value; break;
	case 17: ArmourPenetration = Value; break; case 18: Sway = Value; break; case 19: SideKick = Value; break;
	case 20: Recovery = Value; break; case 21: ScatterGrowth = Value; break;
	default: checkf(false, TEXT("Weapon stat index %d out of range"), Index); break;
	}
}

FAshfallWeaponStats FAshfallWeaponStats::ScrapPistol()
{
	FAshfallWeaponStats S;
	S.Damage = 34; S.FireInterval = .28f; S.Range = 40; S.Recoil = 22; S.NanoMax = 100; S.NanoPerShot = 9; S.NanoRegen = 30; S.AimAssist = 3.5f;
	S.Accuracy = 22; S.Spread = 1.8f; S.Sway = .35f; S.SideKick = .28f; S.Recovery = .26f; S.ScatterGrowth = .14f;
	return S;
}

FAshfallWeaponStats FAshfallWeaponStats::DefaultMin()
{
	FAshfallWeaponStats S;
	S.Damage = 1; S.FireInterval = .08f; S.Range = 10; S.Recoil = 0; S.NanoMax = 20; S.NanoPerShot = 1; S.NanoRegen = 1; S.AimAssist = 0;
	return S;
}

FAshfallWeaponStats FAshfallWeaponStats::DefaultMax()
{
	FAshfallWeaponStats S;
	S.Damage = 400; S.FireInterval = 2; S.Range = 200; S.Recoil = 100; S.NanoMax = 400; S.NanoPerShot = 60; S.NanoRegen = 200; S.AimAssist = 12;
	S.Accuracy = 100; S.Spread = 180; S.CriticalChance = 100; S.CriticalMultiplier = 10; S.ProjectileVelocity = 10000; S.ReloadTime = 60;
	S.HeatGeneration = 1000; S.Cooling = 1000; S.Durability = 100000; S.ArmourPenetration = 100; S.Sway = 20; S.SideKick = 20; S.Recovery = 5;
	S.ScatterGrowth = 5;
	return S;
}

bool FAshfallWeaponStats::Approximately(const FAshfallWeaponStats& Other) const
{
	for (int32 Index = 0; Index < Count; ++Index)
	{
		if (FMath::Abs(Get(Index) - Other.Get(Index)) > .0005f)
		{
			return false;
		}
	}
	return true;
}

FString FAshfallWeaponStats::ToString() const
{
	TArray<FString> Parts;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		Parts.Add(Ids()[Index] + TEXT("=") + FString::SanitizeFloat(Get(Index)));
	}
	return FString::Join(Parts, TEXT(", "));
}

// ---- Catalog lookups -----------------------------------------------------------------------------------------------

FString FAshfallCraftingCatalog::Label(const TArray<FAshfallIdLabel>& Set, const FString& Id)
{
	for (const FAshfallIdLabel& Row : Set)
	{
		if (Row.Id.Equals(Id, ESearchCase::CaseSensitive) && !Row.Label.IsEmpty())
		{
			return Row.Label;
		}
	}
	return Id;
}

const FAshfallStatLabel* FAshfallCraftingCatalog::Stat(const FString& StatId) const
{
	return StatLabels.FindByPredicate([&StatId](const FAshfallStatLabel& Row) { return Row.Stat.Equals(StatId, ESearchCase::CaseSensitive); });
}

const FAshfallCraftRecipe* FAshfallCraftingCatalog::FindRecipe(const FString& RecipeId) const
{
	return Recipes.FindByPredicate([&RecipeId](const FAshfallCraftRecipe& Row) { return Row.Id.Equals(RecipeId, ESearchCase::CaseSensitive); });
}

FAshfallCraftRecipe* FAshfallCraftingCatalog::FindRecipe(const FString& RecipeId)
{
	return Recipes.FindByPredicate([&RecipeId](const FAshfallCraftRecipe& Row) { return Row.Id.Equals(RecipeId, ESearchCase::CaseSensitive); });
}

const FAshfallLootTable* FAshfallCraftingCatalog::FindLootTable(const FString& TableId) const
{
	return LootTables.FindByPredicate([&TableId](const FAshfallLootTable& Row) { return Row.Id.Equals(TableId, ESearchCase::CaseSensitive); });
}

const FAshfallCraftWeapon* FAshfallCraftingCatalog::FindWeapon(const FString& WeaponId) const
{
	return Weapons.FindByPredicate([&WeaponId](const FAshfallCraftWeapon& Row) { return Row.Id.Equals(WeaponId, ESearchCase::CaseSensitive); });
}

const FAshfallCraftModifier* FAshfallCraftingCatalog::FindModifierByItem(FName ItemId) const
{
	return Modifiers.FindByPredicate([ItemId](const FAshfallCraftModifier& Row) { return !ItemId.IsNone() && Row.ItemId == ItemId; });
}

// ---- JSON ----------------------------------------------------------------------------------------------------------

namespace AshfallCraftingJson
{
	using namespace AshfallJson;

	static TArray<float> FloatArray(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<float> Result;
		const TArray<TSharedPtr<FJsonValue>>* Array = nullptr;
		if (Object.IsValid() && Object->TryGetArrayField(Field, Array) && Array)
		{
			for (const TSharedPtr<FJsonValue>& Value : *Array)
			{
				double Number = 0.0;
				if (Value.IsValid() && Value->TryGetNumber(Number))
				{
					Result.Add(float(Number));
				}
			}
		}
		return Result;
	}

	static FName Name(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		const FString Text = GetString(Object, Field);
		return Text.IsEmpty() ? NAME_None : FName(*Text);
	}

	static FAshfallWeaponStats Stats(const TSharedPtr<FJsonObject>& Object, const FAshfallWeaponStats& Default)
	{
		if (!Object.IsValid())
		{
			return Default;
		}
		FAshfallWeaponStats Result;
		for (int32 Index = 0; Index < FAshfallWeaponStats::Count; ++Index)
		{
			Result.Set(Index, float(GetNumber(Object, *FAshfallWeaponStats::Ids()[Index], 0.0)));
		}
		return Result;
	}

	static TArray<FAshfallCraftIngredient> Ingredients(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallCraftIngredient> Result;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			Result.Emplace(GetString(Row, TEXT("kind")), GetString(Row, TEXT("id")), GetInt(Row, TEXT("quantity")), GetString(Row, TEXT("stage")));
		}
		return Result;
	}

	static TArray<FAshfallCraftRequirement> Requirements(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallCraftRequirement> Result;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			FAshfallCraftRequirement& Requirement = Result.AddDefaulted_GetRef();
			Requirement.Stat = GetString(Row, TEXT("stat"));
			Requirement.Minimum = float(GetNumber(Row, TEXT("minimum")));
		}
		return Result;
	}

	static TArray<FAshfallIdLabel> Labels(const TSharedPtr<FJsonObject>& Object, const TCHAR* Field)
	{
		TArray<FAshfallIdLabel> Result;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, Field))
		{
			Result.Add({ GetString(Row, TEXT("id")), GetString(Row, TEXT("label")) });
		}
		return Result;
	}
}

bool FAshfallCraftingCatalog::Parse(const FString& JsonText, FAshfallCraftingCatalog& OutCatalog, FString& OutError)
{
	using namespace AshfallJson;
	using namespace AshfallCraftingJson;
	TSharedPtr<FJsonObject> Root;
	if (!ParseObject(JsonText, Root, OutError))
	{
		return false;
	}
	const FString Schema = GetString(Root, TEXT("schema"));
	if (!Schema.IsEmpty() && !Schema.StartsWith(TEXT("ashfall-port/data/CraftingCatalog/")))
	{
		OutError = FString::Printf(TEXT("Not a crafting catalog (schema %s)"), *Schema);
		return false;
	}
	FAshfallCraftingCatalog C;
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("weapons")))
	{
		FAshfallCraftWeapon& W = C.Weapons.AddDefaulted_GetRef();
		W.Id = GetString(Row, TEXT("id"));
		W.Name = GetString(Row, TEXT("name"));
		W.ItemId = Name(Row, TEXT("itemId"));
		W.RecipeId = GetString(Row, TEXT("recipeId"));
		W.Stats = Stats(GetObject(Row, TEXT("stats")), FAshfallWeaponStats::ScrapPistol());
		W.MinStats = Stats(GetObject(Row, TEXT("minStats")), FAshfallWeaponStats::DefaultMin());
		W.MaxStats = Stats(GetObject(Row, TEXT("maxStats")), FAshfallWeaponStats::DefaultMax());
		W.Slots = GetStringArray(Row, TEXT("slots"));
		W.WearPerShot = float(GetNumber(Row, TEXT("wearPerShot")));
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("modifiers")))
	{
		FAshfallCraftModifier& M = C.Modifiers.AddDefaulted_GetRef();
		M.Id = GetString(Row, TEXT("id"));
		M.ItemId = Name(Row, TEXT("itemId"));
		M.Slot = GetString(Row, TEXT("slot"));
		M.WeaponIds = GetStringArray(Row, TEXT("weaponIds"));
		for (const TSharedPtr<FJsonObject>& Effect : GetObjectArray(Row, TEXT("effects")))
		{
			FAshfallCraftEffect& E = M.Effects.AddDefaulted_GetRef();
			E.Stat = GetString(Effect, TEXT("stat"));
			E.Op = GetString(Effect, TEXT("op"));
			E.Value = float(GetNumber(Effect, TEXT("value")));
			E.ByQuality = FloatArray(Effect, TEXT("byQuality"));
		}
		M.Requirements = Requirements(Row, TEXT("requirements"));
		M.RequiredTools = GetStringArray(Row, TEXT("requiredTools"));
		M.QualityScale = FloatArray(Row, TEXT("qualityScale"));
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("stations")))
	{
		C.Stations.Add({ GetString(Row, TEXT("id")), GetString(Row, TEXT("name")), GetStringArray(Row, TEXT("tools")) });
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("recipes")))
	{
		FAshfallCraftRecipe& R = C.Recipes.AddDefaulted_GetRef();
		R.Id = GetString(Row, TEXT("id"));
		R.Name = GetString(Row, TEXT("name"));
		R.StationId = GetString(Row, TEXT("stationId"));
		R.RequiresWeaponId = GetString(Row, TEXT("requiresWeaponId"));
		R.OutputItemId = Name(Row, TEXT("outputItemId"));
		R.OutputWeaponId = GetString(Row, TEXT("outputWeaponId"));
		R.OutputSlots = GetStringArray(Row, TEXT("outputSlots"));
		R.Inputs = Ingredients(Row, TEXT("inputs"));
		R.OutputQuantity = GetInt(Row, TEXT("outputQuantity"), 1);
		R.bKnownByDefault = GetBool(Row, TEXT("knownByDefault"));
		for (const TSharedPtr<FJsonObject>& Unlock : GetObjectArray(Row, TEXT("unlocks")))
		{
			R.Unlocks.Add({ GetString(Unlock, TEXT("type")), GetString(Unlock, TEXT("id")) });
		}
		R.Requirements = Requirements(Row, TEXT("requirements"));
		R.RequiredTools = GetStringArray(Row, TEXT("requiredTools"));
		R.RequiredSchematics = GetStringArray(Row, TEXT("requiredSchematics"));
		R.Group = ParseGroup(GetString(Row, TEXT("group")));
		if (const TSharedPtr<FJsonValue> GroupValue = Row->TryGetField(TEXT("group")); GroupValue.IsValid() && GroupValue->Type == EJson::Number)
		{
			R.Group = EAshfallRecipeGroup(FMath::Clamp(int32(GroupValue->AsNumber()), 0, int32(EAshfallRecipeGroup::Implant)));
		}
		R.LockedHint = GetString(Row, TEXT("lockedHint"));
		R.CraftSeconds = float(GetNumber(Row, TEXT("craftSeconds")));
		R.Skill = GetString(Row, TEXT("skill"));
		R.CraftXp = GetInt(Row, TEXT("craftXp"));
		R.SkillUse = float(GetNumber(Row, TEXT("skillUse")));
		R.Assembly = GetString(Row, TEXT("assembly"));
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("lootTables")))
	{
		FAshfallLootTable& T = C.LootTables.AddDefaulted_GetRef();
		T.Id = GetString(Row, TEXT("id"));
		for (const TSharedPtr<FJsonObject>& Entry : GetObjectArray(Row, TEXT("entries")))
		{
			T.Entries.Emplace(Name(Entry, TEXT("itemId")), GetInt(Entry, TEXT("minQuantity"), 1), GetInt(Entry, TEXT("maxQuantity"), 1),
				float(GetNumber(Entry, TEXT("chance"), 1.0)), GetInt(Entry, TEXT("pityAfter")), GetBool(Entry, TEXT("guaranteeUntilCollected")));
		}
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("nodeGifts")))
	{
		C.NodeGifts.Add({ GetString(Row, TEXT("topic")), Name(Row, TEXT("itemId")), GetString(Row, TEXT("flag")), GetInt(Row, TEXT("quantity"), 1) });
	}
	if (const TSharedPtr<FJsonObject> Rules = GetObject(Root, TEXT("condition")))
	{
		FAshfallConditionRules& R = C.Condition;
		R.SpreadBelow = float(GetNumber(Rules, TEXT("spreadBelow"), R.SpreadBelow));
		R.SpreadMaxScale = float(GetNumber(Rules, TEXT("spreadMaxScale"), R.SpreadMaxScale));
		R.MisfireBelow = float(GetNumber(Rules, TEXT("misfireBelow"), R.MisfireBelow));
		R.MisfireMaxChance = float(GetNumber(Rules, TEXT("misfireMaxChance"), R.MisfireMaxChance));
		if (Rules->HasField(TEXT("repairAmounts")))
		{
			R.RepairAmounts = FloatArray(Rules, TEXT("repairAmounts"));
		}
		R.CapLossPerRepair = float(GetNumber(Rules, TEXT("capLossPerRepair"), R.CapLossPerRepair));
		R.BrokenBelow = float(GetNumber(Rules, TEXT("brokenBelow"), R.BrokenBelow));
		R.RepairSeconds = float(GetNumber(Rules, TEXT("repairSeconds"), R.RepairSeconds));
		R.RepairTool = GetString(Rules, TEXT("repairTool"), R.RepairTool);
		R.OverhaulStationId = GetString(Rules, TEXT("overhaulStationId"), R.OverhaulStationId);
		R.OverhaulInputs = Ingredients(Rules, TEXT("overhaulInputs"));
	}
	C.UseGainCap = float(GetNumber(Root, TEXT("useGainCap"), C.UseGainCap));
	C.UseRepeatFactor = float(GetNumber(Root, TEXT("useRepeatFactor"), C.UseRepeatFactor));
	C.SlotLabels = Labels(Root, TEXT("slotLabels"));
	C.TagLabels = Labels(Root, TEXT("tagLabels"));
	C.GroupLabels = Labels(Root, TEXT("groupLabels"));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Root, TEXT("statLabels")))
	{
		FAshfallStatLabel& L = C.StatLabels.AddDefaulted_GetRef();
		L.Stat = GetString(Row, TEXT("stat"));
		L.Label = GetString(Row, TEXT("label"));
		L.Format = GetString(Row, TEXT("format"), TEXT("0.#"));
		L.Unit = GetString(Row, TEXT("unit"));
		L.bLowerIsBetter = GetBool(Row, TEXT("lowerIsBetter"));
	}
	C.RattleClips = GetStringArray(Root, TEXT("rattleClips"));
	C.DamperClips = GetStringArray(Root, TEXT("damperClips"));
	OutCatalog = MoveTemp(C);
	return true;
}

bool FAshfallCraftingCatalog::LoadFile(const FString& Path, FAshfallCraftingCatalog& OutCatalog, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		OutError = FString::Printf(TEXT("Cannot read %s"), *Path);
		return false;
	}
	if (!Parse(Text, OutCatalog, OutError))
	{
		OutError = FString::Printf(TEXT("%s: %s"), *Path, *OutError);
		return false;
	}
	return true;
}
