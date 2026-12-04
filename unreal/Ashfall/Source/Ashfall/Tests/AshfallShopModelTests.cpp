// Ports of Unity Tests/Editor/ShopModelTests.cs and the catalog cases of ShopSellTests.cs (against Fixtures/city_catalog.json,
// a subset of CityCatalog.asset), plus the counter lists of MerchantStock for Mira's profile.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallDataLoader.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallShopModel.h"

namespace AshfallShopTests
{
	static TArray<FAshfallItemSpec> Items()
	{
		using AshfallTests::Item;
		return { Item(TEXT("water_flask"), TEXT("Water Flask"), 4, 2), Item(TEXT("medkit"), TEXT("Medkit"), 9, 4),
			Item(TEXT("scrap_coil"), TEXT("Scrap Coil"), 2, 1, 1) };
	}

	static bool City(FAutomationTestBase& Test, FAshfallCityCatalog& Out)
	{
		FString Error;
		const bool bOk = FAshfallDataLoader::LoadCatalogFile(AshfallTests::Fixture(TEXT("city_catalog.json")), Out, Error);
		Test.TestTrue(*FString::Printf(TEXT("fixture catalog loads (%s)"), *Error), bOk);
		return bOk;
	}

	static void Give(FAutomationTestBase& Test, FAshfallShopModel& Pack, const TArray<FAshfallShopModel::FChange>& Changes)
	{
		FString Reason;
		Test.TestTrue(TEXT("give"), Pack.TryApply(Changes, 0, Reason));
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopBuyAndSellEachTransferExactlyOne, "Ashfall.Shop.BuyAndSellEachTransferExactlyOne", AshfallTests::Flags)
bool FAshfallShopBuyAndSellEachTransferExactlyOne::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	S.Initialize(AshfallShopTests::Items());
	FString M;
	TestTrue(TEXT("buy flask"), S.Trade(FName(TEXT("water_flask")), true, M));
	TestEqual(TEXT("credits after buy"), S.GetCredits(), 21);
	TestEqual(TEXT("flask"), S.Quantity(FName(TEXT("water_flask"))), 1);
	TestTrue(TEXT("sell coil"), S.Trade(FName(TEXT("scrap_coil")), false, M));
	TestEqual(TEXT("credits after sell"), S.GetCredits(), 22);
	TestEqual(TEXT("coil"), S.Quantity(FName(TEXT("scrap_coil"))), 0);
	TestEqual(TEXT("purchases"), S.GetPurchases(), 1);
	TestEqual(TEXT("sales"), S.GetSales(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopFailedTradesDoNotChangeAnyBalance, "Ashfall.Shop.FailedTradesDoNotChangeAnyBalance", AshfallTests::Flags)
bool FAshfallShopFailedTradesDoNotChangeAnyBalance::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	S.Initialize(AshfallShopTests::Items(), 3);
	FString M;
	TestFalse(TEXT("cannot afford"), S.Trade(FName(TEXT("water_flask")), true, M));
	TestFalse(TEXT("none to sell"), S.Trade(FName(TEXT("medkit")), false, M));
	TestFalse(TEXT("unknown"), S.Trade(FName(TEXT("unknown")), true, M));
	TestFalse(TEXT("null"), S.Trade(NAME_None, false, M));
	TestEqual(TEXT("credits"), S.GetCredits(), 3);
	TestEqual(TEXT("coil"), S.Quantity(FName(TEXT("scrap_coil"))), 1);
	TestEqual(TEXT("counters"), S.GetPurchases() + S.GetSales(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopOverflowCannotLoseAnItem, "Ashfall.Shop.OverflowCannotLoseAnItem", AshfallTests::Flags)
bool FAshfallShopOverflowCannotLoseAnItem::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	S.Initialize(AshfallShopTests::Items(), MAX_int32);
	FString M;
	TestFalse(TEXT("overflowing sale"), S.Trade(FName(TEXT("scrap_coil")), false, M));
	TestEqual(TEXT("credits"), S.GetCredits(), MAX_int32);
	TestEqual(TEXT("coil"), S.Quantity(FName(TEXT("scrap_coil"))), 1);
	TestEqual(TEXT("sales"), S.GetSales(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopGrantAddsItemsAndCreditsTogether, "Ashfall.Shop.GrantAddsItemsAndCreditsTogether", AshfallTests::Flags)
bool FAshfallShopGrantAddsItemsAndCreditsTogether::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	S.Initialize(AshfallShopTests::Items());
	FString M;
	TestTrue(TEXT("grant"), S.Grant(FName(TEXT("scrap_coil")), 2, 15, M));
	TestEqual(TEXT("credits"), S.GetCredits(), 40);
	TestEqual(TEXT("coil"), S.Quantity(FName(TEXT("scrap_coil"))), 3);
	TestEqual(TEXT("counters"), S.GetPurchases() + S.GetSales(), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopFailedGrantChangesNothing, "Ashfall.Shop.FailedGrantChangesNothing", AshfallTests::Flags)
bool FAshfallShopFailedGrantChangesNothing::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	S.Initialize(AshfallShopTests::Items(), MAX_int32);
	FString M;
	TestFalse(TEXT("credit overflow"), S.Grant(FName(TEXT("scrap_coil")), 1, 1, M));
	TestFalse(TEXT("unknown"), S.Grant(FName(TEXT("unknown")), 1, 0, M));
	TestFalse(TEXT("negative"), S.Grant(FName(TEXT("scrap_coil")), -1, 0, M));
	TestEqual(TEXT("credits"), S.GetCredits(), MAX_int32);
	TestEqual(TEXT("coil"), S.Quantity(FName(TEXT("scrap_coil"))), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopCatalogEditsCannotMutateAnExistingSession, "Ashfall.Shop.CatalogEditsCannotMutateAnExistingSession", AshfallTests::Flags)
bool FAshfallShopCatalogEditsCannotMutateAnExistingSession::RunTest(const FString& Parameters)
{
	TArray<FAshfallItemSpec> Data = AshfallShopTests::Items();
	FAshfallShopModel S;
	S.Initialize(Data);
	Data[0].BuyPrice = 100;
	FString M;
	TestTrue(TEXT("buy"), S.Trade(FName(TEXT("water_flask")), true, M));
	TestEqual(TEXT("credits"), S.GetCredits(), 21);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopTradeBuyAtMaxStack, "Ashfall.Shop.TradeBuyAtMaxStackReportsLimitAndNullChangesAreSafe", AshfallTests::Flags)
bool FAshfallShopTradeBuyAtMaxStack::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	S.Initialize({ AshfallTests::Item(TEXT("optic"), TEXT("Optic Suite"), 10, 4, 0, 1) }, 50);
	FString M;
	TestTrue(TEXT("first"), S.Trade(FName(TEXT("optic")), true, M));
	TestFalse(TEXT("second"), S.Trade(FName(TEXT("optic")), true, M));
	TestTrue(TEXT("limit message"), M.Contains(TEXT("limit 1")));
	TestEqual(TEXT("credits"), S.GetCredits(), 40);
	FString Reason;
	TestTrue(TEXT("empty change"), S.CanApply({}, 0, Reason));
	TestEqual(TEXT("reason"), Reason, FString(TEXT("ok")));
	TestTrue(TEXT("credit-only apply"), S.TryApply({}, 5, Reason));
	TestEqual(TEXT("credits after"), S.GetCredits(), 45);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopInvalidDefinitionsAreRefused, "Ashfall.Shop.InvalidDefinitionsAreRefused", AshfallTests::Flags)
bool FAshfallShopInvalidDefinitionsAreRefused::RunTest(const FString& Parameters)
{
	FAshfallShopModel S;
	FAshfallItemSpec Bad = AshfallTests::Item(TEXT("bad"), TEXT("Bad"), 1, 1, 5, 2);
	TestFalse(TEXT("starting quantity above cap"), S.Initialize({ Bad }));
	TestFalse(TEXT("negative credits"), S.Initialize(AshfallShopTests::Items(), -1));
	TArray<FAshfallItemSpec> Duplicate = AshfallShopTests::Items();
	const FAshfallItemSpec First = Duplicate[0];   // copy: TArray::Add asserts on an element of the same array
	Duplicate.Add(First);
	TestFalse(TEXT("duplicate ids"), S.Initialize(Duplicate));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopCatalogSellRules, "Ashfall.Shop.CatalogSellRulesFollowRarityAndKind", AshfallTests::Flags)
bool FAshfallShopCatalogSellRules::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog City;
	if (!AshfallShopTests::City(*this, City))
	{
		return false;
	}
	TArray<FString> Salvage;
	for (const FAshfallItemSpec& Item : City.Items)
	{
		const bool bRaw = Item.HasTag(TEXT("salvage")) && Item.Rarity != EAshfallItemRarity::Rare && Item.Id != FName(TEXT("scrap_coil"));
		TestTrue(*FString::Printf(TEXT("%s buys as salvage only when raw"), *Item.Id.ToString()), FAshfallShopModel::BuysAsSalvage(&Item) == bRaw);
		if (bRaw)
		{
			TestTrue(*FString::Printf(TEXT("%s sell price 1-5"), *Item.Id.ToString()), Item.SellPrice >= 1 && Item.SellPrice <= 5);
			TestEqual(*FString::Printf(TEXT("%s buy price"), *Item.Id.ToString()), Item.BuyPrice, 0);
			Salvage.Add(Item.Id.ToString());
		}
		if (Item.Rarity == EAshfallItemRarity::Rare)
		{
			TestTrue(*FString::Printf(TEXT("%s rare is excluded"), *Item.Id.ToString()), Item.bExcludeFromTrade);
		}
	}
	Salvage.Sort();
	TestEqual(TEXT("salvage set"), FString::Join(Salvage, TEXT(",")), FString(TEXT("copper_filament,droid_servo_damaged,micro_capacitor,scrap_alloy")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopSalvageSalesAreAtomic, "Ashfall.Shop.SalvageSalesAreAtomicAndNeverBuyBack", AshfallTests::Flags)
bool FAshfallShopSalvageSalesAreAtomic::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog City;
	if (!AshfallShopTests::City(*this, City))
	{
		return false;
	}
	const FName Alloy(TEXT("scrap_alloy")), Capacitor(TEXT("micro_capacitor")), Shard(TEXT("lattice_shard")), Servo(TEXT("droid_servo_damaged"));
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items);
	AshfallShopTests::Give(*this, Pack, { { Alloy, 5 }, { Capacitor, 2 }, { Shard, 1 } });
	FString M;
	TestTrue(TEXT("sell 5 alloy"), Pack.Sell(Alloy, 5, M));
	TestEqual(TEXT("sale message"), M, FString(TEXT("Sold 5 × Scrap Alloy for 5 credits.")));
	TestEqual(TEXT("credits"), Pack.GetCredits(), 30);
	TestEqual(TEXT("alloy"), Pack.Quantity(Alloy), 0);
	TestEqual(TEXT("sales"), Pack.GetSales(), 1);
	TestFalse(TEXT("sell 3 of 2"), Pack.Sell(Capacitor, 3, M));
	TestTrue(TEXT("only 2"), M.Contains(TEXT("only 2")));
	TestEqual(TEXT("capacitors kept"), Pack.Quantity(Capacitor), 2);
	TestEqual(TEXT("credits kept"), Pack.GetCredits(), 30);
	TestFalse(TEXT("sell 0"), Pack.Sell(Capacitor, 0, M));
	TestTrue(TEXT("trade sell capacitor"), Pack.Trade(Capacitor, false, M));
	TestEqual(TEXT("credits after capacitor"), Pack.GetCredits(), 33);
	TestFalse(TEXT("never buys back salvage"), Pack.Trade(Capacitor, true, M));
	TestTrue(TEXT("does not stock"), M.Contains(TEXT("does not stock")));
	TestEqual(TEXT("credits unchanged"), Pack.GetCredits(), 33);
	TestFalse(TEXT("shard untradeable"), Pack.Sell(Shard, 1, M));
	TestTrue(TEXT("not tradeable"), M.Contains(TEXT("not tradeable")));
	TestEqual(TEXT("shard kept"), Pack.Quantity(Shard), 1);

	FAshfallShopModel Rich;
	Rich.Initialize(City.Items, MAX_int32 - 1);
	AshfallShopTests::Give(*this, Rich, { { Servo, 1 } });
	TestFalse(TEXT("credit overflow refuses the sale"), Rich.Sell(Servo, 1, M));
	TestEqual(TEXT("servo kept"), Rich.Quantity(Servo), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopLegacyFlaskAndScrap, "Ashfall.Shop.LegacyFlaskPurchaseAndScrapSaleAreUnchanged", AshfallTests::Flags)
bool FAshfallShopLegacyFlaskAndScrap::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog City;
	if (!AshfallShopTests::City(*this, City))
	{
		return false;
	}
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items, City.StartingCredits);
	FString M;
	TestTrue(TEXT("buy flask"), Pack.Trade(FName(TEXT("water_flask")), true, M));
	TestEqual(TEXT("buy message"), M, FString(TEXT("Bought Water Flask for 4 credits.")));
	TestEqual(TEXT("credits 21"), Pack.GetCredits(), 21);
	TestTrue(TEXT("sell coil"), Pack.Trade(FName(TEXT("scrap_coil")), false, M));
	TestEqual(TEXT("sell message"), M, FString(TEXT("Sold Scrap Coil for 1 credit.")));
	TestEqual(TEXT("credits 22"), Pack.GetCredits(), 22);
	TestTrue(TEXT("buy coil back"), Pack.Trade(FName(TEXT("scrap_coil")), true, M));
	TestEqual(TEXT("credits 20"), Pack.GetCredits(), 20);
	TestEqual(TEXT("purchases"), Pack.GetPurchases(), 2);
	TestEqual(TEXT("sales"), Pack.GetSales(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallShopMiraCounterLists, "Ashfall.Shop.MiraCounterListsFollowHerProfile", AshfallTests::Flags)
bool FAshfallShopMiraCounterLists::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog City;
	if (!AshfallShopTests::City(*this, City))
	{
		return false;
	}
	FAshfallNpcDefinition Mira;
	FString Error;
	TestTrue(TEXT("Mira loads"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::Fixture(TEXT("npc_mira.json")), Mira, Error));
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items, City.StartingCredits);

	auto Ids = [](const TArray<const FAshfallItemSpec*>& List)
	{
		TArray<FString> Out;
		for (const FAshfallItemSpec* Item : List)
		{
			Out.Add(Item->Id.ToString());
		}
		return FString::Join(Out, TEXT(","));
	};
	// Catalog order. Field Supply-only and provisions-only stock is left to those counters; rare parts never trade.
	TestEqual(TEXT("buy list"), Ids(FAshfallMerchantStock::Items(Pack, Mira.Shop, false)),
		FString(TEXT("water_flask,medkit,scrap_coil,droid_servo_damaged,scrap_alloy,copper_filament,micro_capacitor,field_bandage")));
	TestEqual(TEXT("sell list holds only carried items"), Ids(FAshfallMerchantStock::Items(Pack, Mira.Shop, true)), FString(TEXT("scrap_coil")));

	const FAshfallItemSpec* Servo = Pack.Spec(FName(TEXT("droid_servo_damaged")));
	TestTrue(TEXT("servo uses the parts price"), Servo && FAshfallMerchantStock::UsesPartsPrice(*Servo, Mira.Shop));
	TestEqual(TEXT("servo price"), Servo ? FAshfallMerchantStock::Price(*Servo, Mira.Shop, false) : -1, 10);
	TestEqual(TEXT("servo sells at its salvage price"), Servo ? FAshfallMerchantStock::Price(*Servo, Mira.Shop, true) : -1, 3);

	FString M;
	TestTrue(TEXT("buy a part"), Pack.BuyPart(FName(TEXT("scrap_alloy")), 1, M));
	TestEqual(TEXT("part message"), M, FString(TEXT("Bought Scrap Alloy for 4 credits.")));
	TestFalse(TEXT("rare parts never stock"), Pack.BuyPart(FName(TEXT("lattice_shard")), 1, M));
	return true;
}

#endif
