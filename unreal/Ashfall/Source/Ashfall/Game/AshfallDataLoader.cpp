#include "Game/AshfallDataLoader.h"

#include "Game/AshfallGameLog.h"
#include "Game/AshfallJson.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace AshfallData
{
	static void CheckSchema(const TSharedPtr<FJsonObject>& Root, const TCHAR* Expected)
	{
		const FString Schema = AshfallJson::GetString(Root, TEXT("schema"));
		if (!Schema.IsEmpty() && !Schema.StartsWith(Expected))
		{
			UE_LOG(LogAshfallGame, Warning, TEXT("Data schema '%s' is not '%s'; reading it anyway."), *Schema, Expected);
		}
	}

	static EAshfallItemRarity ReadRarity(const TSharedPtr<FJsonObject>& Object)
	{
		const FString Name = AshfallJson::GetString(Object, TEXT("rarity"));
		if (Name.Equals(TEXT("Uncommon"), ESearchCase::IgnoreCase)) return EAshfallItemRarity::Uncommon;
		if (Name.Equals(TEXT("Rare"), ESearchCase::IgnoreCase)) return EAshfallItemRarity::Rare;
		if (Name.Equals(TEXT("Common"), ESearchCase::IgnoreCase)) return EAshfallItemRarity::Common;
		// Enum written as its number (Unity YAML style).
		const int32 Value = AshfallJson::GetInt(Object, TEXT("rarity"), 0);
		return Value == 2 ? EAshfallItemRarity::Rare : Value == 1 ? EAshfallItemRarity::Uncommon : EAshfallItemRarity::Common;
	}

	static FAshfallItemSpec ReadItem(const TSharedPtr<FJsonObject>& Object)
	{
		FAshfallItemSpec Item;
		Item.Id = FName(*AshfallJson::GetString(Object, TEXT("id")));
		Item.Name = AshfallJson::GetString(Object, TEXT("name"));
		Item.Description = AshfallJson::GetString(Object, TEXT("description"));
		Item.BuyPrice = AshfallJson::GetInt(Object, TEXT("buyPrice"));
		Item.SellPrice = AshfallJson::GetInt(Object, TEXT("sellPrice"));
		Item.StartingQuantity = AshfallJson::GetInt(Object, TEXT("startingQuantity"));
		Item.Tags = AshfallJson::GetStringArray(Object, TEXT("tags"));
		Item.MaxStack = AshfallJson::GetInt(Object, TEXT("maxStack"));
		Item.bExcludeFromTrade = AshfallJson::GetBool(Object, TEXT("excludeFromTrade"));
		Item.Rarity = ReadRarity(Object);
		Item.bSellOnly = AshfallJson::GetBool(Object, TEXT("sellOnly"));
		Item.IdentifyBy = AshfallJson::GetString(Object, TEXT("identifyBy"));
		Item.Icon = AshfallJson::GetString(Object, TEXT("icon"));
		Item.PartsPrice = AshfallJson::GetInt(Object, TEXT("partsPrice"));
		Item.WeightKg = float(AshfallJson::GetNumber(Object, TEXT("weightKg")));
		return Item;
	}

	static FAshfallShopProfile ReadShop(const TSharedPtr<FJsonObject>& Object)
	{
		FAshfallShopProfile Shop;
		if (!Object.IsValid())
		{
			return Shop;
		}
		Shop.Title = AshfallJson::GetString(Object, TEXT("title"), Shop.Title);
		Shop.Subtitle = AshfallJson::GetString(Object, TEXT("subtitle"), Shop.Subtitle);
		Shop.bSupplies = AshfallJson::GetBool(Object, TEXT("supplies"), Shop.bSupplies);
		Shop.bParts = AshfallJson::GetBool(Object, TEXT("parts"), Shop.bParts);
		Shop.bSalvage = AshfallJson::GetBool(Object, TEXT("salvage"), Shop.bSalvage);
		Shop.StockTags = AshfallJson::GetStringArray(Object, TEXT("stockTags"));
		Shop.ExcludeTags = AshfallJson::GetStringArray(Object, TEXT("excludeTags"));
		Shop.bMagazines = AshfallJson::GetBool(Object, TEXT("magazines"), Shop.bMagazines);
		Shop.BuysMadeTags = AshfallJson::GetStringArray(Object, TEXT("buysMade"));
		Shop.BuyPriceScale = float(AshfallJson::GetNumber(Object, TEXT("buyPriceScale"), Shop.BuyPriceScale));
		Shop.SellPriceScale = float(AshfallJson::GetNumber(Object, TEXT("sellPriceScale"), Shop.SellPriceScale));
		Shop.AlignedBuyPriceScale = float(AshfallJson::GetNumber(Object, TEXT("alignedBuyPriceScale"), Shop.AlignedBuyPriceScale));
		Shop.AlignedSellPriceScale = float(AshfallJson::GetNumber(Object, TEXT("alignedSellPriceScale"), Shop.AlignedSellPriceScale));
		Shop.PreferredTags = AshfallJson::GetStringArray(Object, TEXT("preferredTags"));
		Shop.ExtraBuyTags = AshfallJson::GetStringArray(Object, TEXT("extraBuyTags"));
		return Shop;
	}
}

FString FAshfallDataLoader::JsonDirectory()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json"));
}

bool FAshfallDataLoader::ParseCatalog(const FString& JsonText, FAshfallCityCatalog& OutCatalog, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::ParseObject(JsonText, Root, OutError))
	{
		return false;
	}
	AshfallData::CheckSchema(Root, TEXT("ashfall-port/data/"));
	OutCatalog = FAshfallCityCatalog();
	OutCatalog.StartingCredits = AshfallJson::GetInt(Root, TEXT("startingCredits"), 25);
	for (const TSharedPtr<FJsonObject>& Item : AshfallJson::GetObjectArray(Root, TEXT("items")))
	{
		FAshfallItemSpec Spec = AshfallData::ReadItem(Item);
		if (!Spec.Id.IsNone())
		{
			OutCatalog.Items.Add(MoveTemp(Spec));
		}
	}
	using namespace AshfallJson;
	for (const TSharedPtr<FJsonObject>& C : GetObjectArray(Root, TEXT("consumables")))
	{
		FAshfallConsumableSpec Spec;
		Spec.ItemId = FName(*GetString(C, TEXT("itemId")));
		Spec.RestoreHealth = float(GetNumber(C, TEXT("restoreHealth")));
		Spec.RestoreNano = float(GetNumber(C, TEXT("restoreNano")));
		Spec.OverclockSeconds = float(GetNumber(C, TEXT("overclockSeconds")));
		Spec.OverclockRegen = float(GetNumber(C, TEXT("overclockRegen")));
		Spec.RestoreFood = float(GetNumber(C, TEXT("restoreFood")));
		Spec.RestoreWater = float(GetNumber(C, TEXT("restoreWater")));
		Spec.HotbarLabel = GetString(C, TEXT("hotbarLabel"));
		if (!Spec.ItemId.IsNone()) OutCatalog.Consumables.Add(MoveTemp(Spec));
	}
	OutCatalog.ConsumableCooldown = float(GetNumber(Root, TEXT("consumableCooldown"), 1.0));
	if (const TSharedPtr<FJsonObject> S = GetObject(Root, TEXT("survival")))
	{
		FAshfallSurvivalRules& R = OutCatalog.Survival;
		R.bEnabled = GetBool(S, TEXT("enabled"), R.bEnabled);
		R.FoodMinutesToEmpty = float(GetNumber(S, TEXT("foodMinutesToEmpty"), R.FoodMinutesToEmpty));
		R.WaterMinutesToEmpty = float(GetNumber(S, TEXT("waterMinutesToEmpty"), R.WaterMinutesToEmpty));
		R.StartFood = float(GetNumber(S, TEXT("startFood"), R.StartFood));
		R.StartWater = float(GetNumber(S, TEXT("startWater"), R.StartWater));
		R.RunFoodScale = float(GetNumber(S, TEXT("runFoodScale"), R.RunFoodScale));
		R.RunWaterScale = float(GetNumber(S, TEXT("runWaterScale"), R.RunWaterScale));
		R.OutsideWaterScale = float(GetNumber(S, TEXT("outsideWaterScale"), R.OutsideWaterScale));
		R.FoodPerSleptHour = float(GetNumber(S, TEXT("foodPerSleptHour"), R.FoodPerSleptHour));
		R.WaterPerSleptHour = float(GetNumber(S, TEXT("waterPerSleptHour"), R.WaterPerSleptHour));
		R.LowThreshold = float(GetNumber(S, TEXT("lowThreshold"), R.LowThreshold));
		R.LowRegenScale = float(GetNumber(S, TEXT("lowRegenScale"), R.LowRegenScale));
		R.StarvingHealthPerSecond = float(GetNumber(S, TEXT("starvingHealthPerSecond"), R.StarvingHealthPerSecond));
		R.DehydratedHealthPerSecond = float(GetNumber(S, TEXT("dehydratedHealthPerSecond"), R.DehydratedHealthPerSecond));
		R.HealthFloor = float(GetNumber(S, TEXT("healthFloor"), R.HealthFloor));
		R.bDehydrationStopsSprint = GetBool(S, TEXT("dehydrationStopsSprint"), R.bDehydrationStopsSprint);
		R.DownedMinimum = float(GetNumber(S, TEXT("downedMinimum"), R.DownedMinimum));
	}
	for (const TSharedPtr<FJsonObject>& D : GetObjectArray(Root, TEXT("destinations")))
	{
		FAshfallTravelNode Node;
		Node.Id = GetString(D, TEXT("id"));
		Node.Name = GetString(D, TEXT("name"));
		Node.Description = GetString(D, TEXT("description"));
		OutCatalog.Destinations.Add(MoveTemp(Node));
	}
	OutCatalog.TransitionSeconds = float(GetNumber(Root, TEXT("transitionSeconds"), 1.25));
	OutCatalog.Notes = GetString(Root, TEXT("notes"));
	if (OutCatalog.Items.Num() == 0)
	{
		OutError = TEXT("The catalog has no items.");
		return false;
	}
	return true;
}

bool FAshfallDataLoader::ParseNpcDefinition(const FString& JsonText, FAshfallNpcDefinition& OutDefinition, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!AshfallJson::ParseObject(JsonText, Root, OutError))
	{
		return false;
	}
	AshfallData::CheckSchema(Root, TEXT("ashfall-port/data/"));
	OutDefinition = FAshfallNpcDefinition();
	OutDefinition.Id = FName(*AshfallJson::GetString(Root, TEXT("id")));
	if (OutDefinition.Id.IsNone())
	{
		OutError = TEXT("The NPC definition has no id.");
		return false;
	}
	OutDefinition.DisplayName = AshfallJson::GetString(Root, TEXT("displayName"));
	OutDefinition.Role = AshfallJson::GetString(Root, TEXT("role"));
	for (const TSharedPtr<FJsonObject>& Entry : AshfallJson::GetObjectArray(Root, TEXT("entries")))
	{
		FAshfallDialogueEntry& Out = OutDefinition.Entries.AddDefaulted_GetRef();
		Out.Node = AshfallJson::GetString(Entry, TEXT("node"));
		Out.Requires = AshfallJson::GetString(Entry, TEXT("requires"));
	}
	for (const TSharedPtr<FJsonObject>& Node : AshfallJson::GetObjectArray(Root, TEXT("nodes")))
	{
		FAshfallDialogueNode& Out = OutDefinition.Nodes.AddDefaulted_GetRef();
		Out.Id = AshfallJson::GetString(Node, TEXT("id"));
		Out.Title = AshfallJson::GetString(Node, TEXT("title"));
		Out.Text = AshfallJson::GetString(Node, TEXT("text"));
		Out.Voice = AshfallJson::GetString(Node, TEXT("voice"));
		Out.VoiceAsset = AudioAssetPath(Out.Voice);
		Out.Mood = AshfallJson::GetString(Node, TEXT("mood"));
		for (const TSharedPtr<FJsonObject>& Choice : AshfallJson::GetObjectArray(Node, TEXT("choices")))
		{
			FAshfallDialogueChoice& C = Out.Choices.AddDefaulted_GetRef();
			C.Id = AshfallJson::GetString(Choice, TEXT("id"));
			C.Label = AshfallJson::GetString(Choice, TEXT("label"));
			C.Next = AshfallJson::GetString(Choice, TEXT("next"));
			C.Action = AshfallJson::GetString(Choice, TEXT("action"));
			C.Requires = AshfallJson::GetString(Choice, TEXT("requires"));
			C.SetFlag = AshfallJson::GetString(Choice, TEXT("setFlag"));
		}
	}
	OutDefinition.Shop = AshfallData::ReadShop(AshfallJson::GetObject(Root, TEXT("shop")));
	OutDefinition.FirstVisitGift = AshfallJson::GetString(Root, TEXT("firstVisitGift"));
	OutDefinition.FirstVisitGiftCount = FMath::Max(1, AshfallJson::GetInt(Root, TEXT("firstVisitGiftCount"), 1));
	return true;
}

bool FAshfallDataLoader::LoadCatalogFile(const FString& Path, FAshfallCityCatalog& OutCatalog, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		OutError = FString::Printf(TEXT("Cannot read %s"), *Path);
		return false;
	}
	return ParseCatalog(Text, OutCatalog, OutError);
}

bool FAshfallDataLoader::LoadNpcDefinitionFile(const FString& Path, FAshfallNpcDefinition& OutDefinition, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		OutError = FString::Printf(TEXT("Cannot read %s"), *Path);
		return false;
	}
	return ParseNpcDefinition(Text, OutDefinition, OutError);
}

TMap<FName, FAshfallNpcDefinition> FAshfallDataLoader::LoadAllNpcDefinitions(const FString& Directory, TArray<FString>& OutErrors)
{
	TMap<FName, FAshfallNpcDefinition> Result;
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *FPaths::Combine(Directory, TEXT("npc_*.json")), /*Files*/ true, /*Directories*/ false);
	Files.Sort();
	for (const FString& File : Files)
	{
		FAshfallNpcDefinition Definition;
		FString Error;
		if (LoadNpcDefinitionFile(FPaths::Combine(Directory, File), Definition, Error))
		{
			Result.Add(Definition.Id, MoveTemp(Definition));
		}
		else
		{
			OutErrors.Add(FString::Printf(TEXT("%s: %s"), *File, *Error));
		}
	}
	return Result;
}

FSoftObjectPath FAshfallDataLoader::AudioAssetPath(const FString& UnityAssetPath)
{
	static const FString Prefix = TEXT("Assets/AthenHill/Audio/");
	FString Path = UnityAssetPath.TrimStartAndEnd();
	Path.ReplaceInline(TEXT("\\"), TEXT("/"));
	const int32 At = Path.Find(Prefix, ESearchCase::CaseSensitive);
	if (Path.IsEmpty() || At == INDEX_NONE)
	{
		return FSoftObjectPath();
	}
	Path.RightChopInline(At + Prefix.Len());
	int32 Dot = INDEX_NONE;
	int32 Slash = INDEX_NONE;
	Path.FindLastChar(TEXT('.'), Dot);
	Path.FindLastChar(TEXT('/'), Slash);
	if (Dot != INDEX_NONE && Dot > Slash)
	{
		Path.LeftInline(Dot);
	}
	for (TCHAR& Char : Path)
	{
		const bool bKeep = (Char >= TEXT('A') && Char <= TEXT('Z')) || (Char >= TEXT('a') && Char <= TEXT('z'))
			|| (Char >= TEXT('0') && Char <= TEXT('9')) || Char == TEXT('_') || Char == TEXT('/');
		if (!bKeep)
		{
			Char = TEXT('_');
		}
	}
	if (Path.IsEmpty())
	{
		return FSoftObjectPath();
	}
	const FString AssetName = FPaths::GetCleanFilename(Path);
	return FSoftObjectPath(FString::Printf(TEXT("/Game/Ashfall/Ported/Audio/%s.%s"), *Path, *AssetName));
}
