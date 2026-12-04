// JSON loading against hand-made fixtures (subsets of Data/CityCatalog.asset and Data/npc_mira.asset) and the contract's
// audio path rule (port/README.md section 5).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallDataLoader.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDataCatalog, "Ashfall.Data.CatalogFixtureLoads", AshfallTests::Flags)
bool FAshfallDataCatalog::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog Catalog;
	FString Error;
	if (!FAshfallDataLoader::LoadCatalogFile(AshfallTests::Fixture(TEXT("city_catalog.json")), Catalog, Error))
	{
		AddError(Error);
		return false;
	}
	TestEqual(TEXT("starting credits"), Catalog.StartingCredits, 25);
	TestEqual(TEXT("items"), Catalog.Items.Num(), 11);
	const FAshfallItemSpec* Coil = Catalog.FindItem(FName(TEXT("scrap_coil")));
	if (!TestNotNull(TEXT("scrap coil"), Coil))
	{
		return false;
	}
	TestEqual(TEXT("coil name"), Coil->Name, FString(TEXT("Scrap Coil")));
	TestEqual(TEXT("coil starts carried"), Coil->StartingQuantity, 1);
	TestEqual(TEXT("coil sell"), Coil->SellPrice, 1);
	TestTrue(TEXT("coil tags"), Coil->HasTag(TEXT("salvage")) && Coil->HasTag(TEXT("material:conductive")));
	TestEqual(TEXT("coil weight"), Coil->WeightKg, 0.8f, 1e-5f);

	const FAshfallItemSpec* Servo = Catalog.FindItem(FName(TEXT("droid_servo_damaged")));
	TestTrue(TEXT("servo uncommon, sell-only, capped"), Servo && Servo->Rarity == EAshfallItemRarity::Uncommon && Servo->bSellOnly && Servo->MaxStack == 10 && Servo->PartsPrice == 10);
	const FAshfallItemSpec* Shard = Catalog.FindItem(FName(TEXT("lattice_shard")));
	TestTrue(TEXT("shard rare and excluded"), Shard && Shard->Rarity == EAshfallItemRarity::Rare && Shard->bExcludeFromTrade);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDataCatalogTolerant, "Ashfall.Data.CatalogAcceptsUnityStyleNumbersForBooleansAndEnums", AshfallTests::Flags)
bool FAshfallDataCatalogTolerant::RunTest(const FString& Parameters)
{
	const FString Json = TEXT(R"({"schema":"ashfall-port/data/city_catalog/1","startingCredits":7,
		"items":[{"id":"a","name":"A","buyPrice":3,"sellPrice":1,"excludeFromTrade":1,"sellOnly":0,"rarity":2,"tags":["x"]},{"id":"","name":"skipped"}]})");
	FAshfallCityCatalog Catalog;
	FString Error;
	TestTrue(TEXT("parses"), FAshfallDataLoader::ParseCatalog(Json, Catalog, Error));
	TestEqual(TEXT("credits"), Catalog.StartingCredits, 7);
	TestEqual(TEXT("items without an id are skipped"), Catalog.Items.Num(), 1);
	TestTrue(TEXT("1 is true"), Catalog.Items.Num() == 1 && Catalog.Items[0].bExcludeFromTrade);
	TestTrue(TEXT("2 is Rare"), Catalog.Items.Num() == 1 && Catalog.Items[0].Rarity == EAshfallItemRarity::Rare);
	TestFalse(TEXT("broken JSON fails"), FAshfallDataLoader::ParseCatalog(TEXT("{"), Catalog, Error));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDataMira, "Ashfall.Data.MiraFixtureLoads", AshfallTests::Flags)
bool FAshfallDataMira::RunTest(const FString& Parameters)
{
	FAshfallNpcDefinition Mira;
	FString Error;
	if (!FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::Fixture(TEXT("npc_mira.json")), Mira, Error))
	{
		AddError(Error);
		return false;
	}
	TestEqual(TEXT("id"), Mira.Id, FName(TEXT("npc_mira")));
	TestEqual(TEXT("name"), Mira.DisplayName, FString(TEXT("Mira")));
	TestEqual(TEXT("entries"), Mira.Entries.Num(), 2);
	TestEqual(TEXT("nodes"), Mira.Nodes.Num(), 3);
	const FAshfallDialogueNode* Greeting = Mira.FindNode(TEXT("greeting"));
	if (!TestNotNull(TEXT("greeting"), Greeting))
	{
		return false;
	}
	TestEqual(TEXT("greeting choices"), Greeting->Choices.Num(), 2);
	TestEqual(TEXT("browse opens the shop"), Greeting->Choices[0].Action, FString(TEXT("shop")));
	TestEqual(TEXT("leave closes"), Greeting->Choices[1].Action, FString(TEXT("close")));
	TestEqual(TEXT("greeting voice"), Greeting->VoiceAsset.ToString(),
		FString(TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/NpcVoices/npc_mira_greeting.npc_mira_greeting")));
	const FAshfallDialogueNode* NoArmour = Mira.FindNode(TEXT("mira_no_armour"));
	TestTrue(TEXT("choices set the told flag"), NoArmour && NoArmour->Choices.Num() == 2 && NoArmour->Choices[0].SetFlag == TEXT("mira_armour_told"));
	TestEqual(TEXT("shop title"), Mira.Shop.Title, FString(TEXT("Basic General")));
	TestTrue(TEXT("shop lists"), Mira.Shop.bSupplies && Mira.Shop.bParts && Mira.Shop.bSalvage && !Mira.Shop.bMagazines);
	TestEqual(TEXT("excluded tags"), FString::Join(Mira.Shop.ExcludeTags, TEXT(",")), FString(TEXT("field_supply_only,provisions_only")));
	TestEqual(TEXT("gift"), Mira.FirstVisitGift, FString(TEXT("field_bandage")));
	TestEqual(TEXT("gift count"), Mira.FirstVisitGiftCount, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallDataAudioPath, "Ashfall.Data.AudioPathRuleMatchesTheContract", AshfallTests::Flags)
bool FAshfallDataAudioPath::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("contract example"), FAshfallDataLoader::AudioAssetPath(TEXT("Assets/AthenHill/Audio/ElevenLabs/NpcVoices/npc_mira-greeting.wav")).ToString(),
		FString(TEXT("/Game/Ashfall/Ported/Audio/ElevenLabs/NpcVoices/npc_mira_greeting.npc_mira_greeting")));
	TestEqual(TEXT("repo-relative path"), FAshfallDataLoader::AudioAssetPath(TEXT("unity/AthenHill/Assets/AthenHill/Audio/UI/trade-click.wav")).ToString(),
		FString(TEXT("/Game/Ashfall/Ported/Audio/UI/trade_click.trade_click")));
	TestEqual(TEXT("spaces and dots"), FAshfallDataLoader::AudioAssetPath(TEXT("Assets/AthenHill/Audio/Amb/city day.v2.ogg")).ToString(),
		FString(TEXT("/Game/Ashfall/Ported/Audio/Amb/city_day_v2.city_day_v2")));
	TestTrue(TEXT("empty"), FAshfallDataLoader::AudioAssetPath(FString()).IsNull());
	TestTrue(TEXT("outside the audio folder"), FAshfallDataLoader::AudioAssetPath(TEXT("Assets/AthenHill/Data/npc_mira.asset")).IsNull());
	return true;
}

#endif
